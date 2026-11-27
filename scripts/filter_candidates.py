#!/usr/bin/env python
"""Compute filter features for every (document, family phrase) match in the candidate corpus
(data/candidates/*.jsonl.gz) and the keep/drop grid of candidate rules.

Features per (doc, phrase): phrase occurrences; AI-term and safety-term counts in the document,
the nearest distance (characters) from any phrase occurrence to such a term, whether one occurs in
the front matter (title + abstract for peS2o, first 3,000 characters for arXiv); negative-term
presence; peS2o Computer Science tag. Term matches overlapping the phrase itself are ignored, so
"AI alignment" does not count as its own AI term.

Outputs results/filters/features.csv.gz.
Rules are defined in RULES below and reused by score_filters.py and family_tiers.py.
"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from config.filters import (AI_TERMS, AIACRONYM_MIN, CASE_SENSITIVE,  # noqa: E402
                            EXCLUDE_ARXIV_PREFIXES,
                            EXCLUDE_FIELDS, NEGATIVE_TERMS, PHRASE_REQUIRE, PHRASE_TIER3_DROP,
                            SAFETY_TERMS,
                            XGROUPS)  # noqa: E402
from src.match import automaton, iter_matches, lower_same_len  # noqa: E402
from src.variants import iter_variants  # noqa: E402

FRONT_CHARS = 3000
FAR = 10 ** 9
CAND = ROOT / "data" / "candidates"
OUT = ROOT / "results" / "filters"


def build():
    pats = defaultdict(list)
    for v in iter_variants():
        pats[v["query"].lower()].append(("phrase", v["phrase"], v["family"]))
    for t in AI_TERMS:
        pats[t.lower()].append(("ai", t, ""))
    for fam, terms in SAFETY_TERMS.items():
        for t in terms:
            pats[t.lower()].append(("safety", t, fam))
    for grp, terms in XGROUPS.items():
        for t in terms:
            pats[t.lower()].append(("x", t, grp))
    for ph, terms in NEGATIVE_TERMS.items():
        for t in terms:
            pats[t.lower()].append(("neg", t, ph))
    return automaton({k: list(dict.fromkeys(v)) for k, v in pats.items()})


def _nearest(spans, terms):
    """min character gap between any span in `spans` and any term span not overlapping them."""
    best = FAR
    for a, b in spans:
        for c, d in terms:
            if c < b and a < d:          # overlap with this phrase occurrence -> ignored upstream
                continue
            gap = c - b if c >= b else a - d
            best = min(best, max(gap, 0))
    return best


def doc_features(A, rec):
    text = rec["text"]
    low = lower_same_len(text)
    phrases = defaultdict(list)            # (phrase, family) -> spans
    terms = defaultdict(list)              # (kind, family_or_phrase) -> spans
    for s, e, surface, entries in iter_matches(A, text, low):
        for kind, label, fam in entries:
            if kind != "phrase" and label in CASE_SENSITIVE and surface != label:
                continue
            if kind == "phrase":
                phrases[(label, fam)].append((s, e))
            elif kind == "ai":
                terms[("ai", "")].append((s, e))
            elif kind == "safety":
                terms[("safety", fam)].append((s, e))
            elif kind == "x":
                terms[("x", fam)].append((s, e))
            else:
                terms[("neg", fam)].append((s, e))
    if not phrases:
        return []
    m = rec.get("meta") or {}
    if rec["subset"] == "pes2o":
        front_len = len((m.get("title") or "")) + len(m.get("abstract") or "") + 4
        front_len = min(max(front_len, 500), len(text))   # text starts with title + abstract
        fos = (m.get("s2fieldsofstudy") or []) + (m.get("extfieldsofstudy") or [])
        cs = "Computer Science" in fos
        fos_str = ";".join(sorted(set(fos)))
    else:
        front_len, cs, fos_str = FRONT_CHARS, None, ""
    rows = []
    for (ph, fam), spans in phrases.items():
        def clean(lst):
            """drop term matches overlapping the phrase, then collapse nested/overlapping terms
            ("large language models" also matches "language models") into one occurrence."""
            out = []
            for c, d in sorted((c, d) for c, d in lst if not any(c < b and a < d for a, b in spans)):
                if out and c < out[-1][1]:
                    out[-1] = (out[-1][0], max(d, out[-1][1]))
                else:
                    out.append((c, d))
            return out
        ai = clean(terms[("ai", "")])
        saf = clean(terms[("safety", "generic")] + terms[("safety", fam)])
        neg = terms[("neg", ph)]
        xfeat = {}
        for g in XGROUPS:
            xs = clean(terms[("x", g)])
            xfeat[f"n_x_{g}"] = len(xs)
            xfeat[f"front_x_{g}"] = any(c < front_len for c, _ in xs)
        rows.append({
            "subset": rec["subset"], "doc_id": rec["id"], "arxiv_id": m.get("arxiv_id"),
            "family": fam, "phrase": ph,
            "n_phrase": len(spans), "n_chars": len(text), "cs": cs, "fos": fos_str,
            "n_ai": len(ai), "d_ai": _nearest(spans, ai), "front_ai": any(c < front_len for c, _ in ai),
            "n_safety": len(saf), "d_safety": _nearest(spans, saf),
            "front_safety": any(c < front_len for c, _ in saf),
            "n_neg": len(neg),
            **xfeat,
            "phrase_in_front": any(a < front_len for a, _ in spans),
        })
    return rows


# ---- candidate rules: name -> function(feature DataFrame) -> boolean Series
def _scope(df, kind, scope):
    n, d, fr = df[f"n_{kind}"], df[f"d_{kind}"], df[f"front_{kind}"]
    return {"doc": n >= 1, "doc3": n >= 3, "doc5": n >= 5, "w500": d <= 500, "w1000": d <= 1000,
            "w2000": d <= 2000, "front": fr}[scope]


SCOPES = ["doc", "doc3", "doc5", "w500", "w1000", "w2000", "front"]


def rules():
    R = {"all": lambda df: pd.Series(True, index=df.index),
         "none": lambda df: pd.Series(False, index=df.index)}
    for sc in SCOPES:
        R[f"ai:{sc}"] = lambda df, sc=sc: _scope(df, "ai", sc)
        R[f"ai:{sc}+noneg"] = lambda df, sc=sc: _scope(df, "ai", sc) & (df.n_neg == 0)
        # "+cs": peS2o paper tagged Computer Science, OR an AI term in its title/abstract (policy /
        # social-science papers about AI are rarely tagged CS); arXiv papers always pass
        R[f"ai:{sc}+cs"] = lambda df, sc=sc: _scope(df, "ai", sc) & ((df.cs != False) | df.front_ai)  # noqa: E712
        for sc2 in SCOPES:
            R[f"ai:{sc}&safety:{sc2}"] = (lambda df, sc=sc, sc2=sc2:
                                         _scope(df, "ai", sc) & _scope(df, "safety", sc2))
    return R


RULES = rules()

# Override-only rules: scored by score_filters.py but never chosen automatically; a phrase uses
# them only through config/filters.py RULE_OVERRIDES (each approved by the user, 2026-11-27).
ABSTRACT_CHARS = 3000      # peS2o records shorter than this are title + abstract only (S2AG)


def _abstract_ai(df):
    """abstract-only peS2o record with an AI term in its title/abstract."""
    return (df.subset == "pes2o") & (df.n_chars < ABSTRACT_CHARS) & df.front_ai


RULES["ai:doc5+cs|abstract"] = lambda df: RULES["ai:doc5+cs"](df) | _abstract_ai(df)
RULES["advml:doc"] = lambda df: df.n_x_advml >= 1          # >= 1 adversarial-ML term
OVERRIDE_ONLY = {"ai:doc5+cs|abstract": "tier2", "advml:doc": "tier3"}


AI_DENSE = 20      # a document with >= this many AI terms is not dropped by a passing mention
STRONG_MIN = 3     # >= this many strong AI-safety terms = "strong connection to AI safety"


def field_excluded(df):
    """peS2o fields of study / arXiv primary categories excluded by the user (astrophysics,
    high-energy physics, materials science); a peS2o paper also tagged Computer Science stays."""
    fos = df.fos.fillna("").astype(str)
    pe = (df.subset == "pes2o") & fos.str.contains("|".join(EXCLUDE_FIELDS)) & (df.cs != True)  # noqa: E712
    cat = df.get("primary_category", pd.Series("", index=df.index)).fillna("").astype(str)
    ax = (df.subset != "pes2o") & cat.str.startswith(tuple(EXCLUDE_ARXIV_PREFIXES))
    return pe | ax


def excluded(df, tier):
    """exclusions applied on top of every phrase's chosen rule (config/filters.py XGROUPS etc.).
    True = drop from this tier. Thresholds were checked against all labeled rows (dev set + the
    behavioral_evaluations review sheet): none of these drops a labeled AI-safety document except
    the HCI rule (one user study of deceptive AI explanations, relabeled 1 under the HCI rule)."""
    low_ai = df.n_ai < AI_DENSE
    x = (df.front_x_notai | ((df.n_x_notai > 0) & low_ai)
         | ((df.front_x_radar | (df.n_x_radar > 0)) & low_ai)   # radar: AI-dense papers kept (2026-11-27)
         | field_excluded(df)
         | (df.n_x_aiacronym >= AIACRONYM_MIN))      # "AI" = avian influenza / insemination
    for ph, rule in PHRASE_REQUIRE.items():
        x = x | ((df.phrase == ph) & ~RULES[rule](df))
    if tier == "tier3":
        weak = df.n_x_strong < STRONG_MIN
        x = (x | (df.front_x_av & weak) | df.front_x_imgalign
             | (df.front_x_hci & weak))          # HCI: all families (approved 2026-11-26)
        for ph, drops in PHRASE_TIER3_DROP.items():
            for grp, k, keep_strong in drops:
                d = (df.phrase == ph) & (df[f"n_x_{grp}"] >= k)
                if keep_strong is not None:
                    d = d & (df.n_x_strong < keep_strong)
                x = x | d
    return x


META = ROOT / "data" / "arxiv_meta"


def arxiv_meta():
    """arxiv_id -> primary_category, s2 corpusId, title (scripts/fetch_arxiv_meta.py)."""
    rows = {}
    for name in ("arxiv", "s2"):
        p = META / f"{name}.jsonl"
        if not p.exists():
            continue
        for line in open(p):
            r = json.loads(line)
            if r.get("missing"):
                continue
            d = rows.setdefault(r["arxiv_id"], {})
            if name == "arxiv":
                d.update(primary_category=r["primary_category"], arxiv_title=r["title"])
            else:
                d.update(s2_corpus_id=r.get("corpusId"), s2_title=r.get("title"))
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("arxiv_id").reset_index()


def load_features():
    """features + arXiv metadata + canonical document key `doc_key` that merges an arXiv paper
    and its peS2o copy (peS2o id = Semantic Scholar corpusId)."""
    f = pd.read_csv(OUT / "features.csv.gz", dtype={"doc_id": str, "arxiv_id": str})
    m = arxiv_meta()
    if len(m):
        f = f.merge(m, on="arxiv_id", how="left")
    else:
        f["s2_corpus_id"] = None
    cid = pd.to_numeric(f.s2_corpus_id, errors="coerce").astype("Int64").astype(str)
    f["doc_key"] = ("s2:" + f.doc_id).where(
        f.subset == "pes2o", ("s2:" + cid).where(f.s2_corpus_id.notna(), "arxiv:" + f.arxiv_id.astype(str)))
    return f


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    A = build()
    rows = []
    for f in sorted(CAND.glob("*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                rows += doc_features(A, json.loads(line))
        print(f"{f.name}: {len(rows):,} (doc, phrase) rows so far", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "features.csv.gz", index=False)
    print(f"{len(df):,} (doc, phrase) rows, {df.doc_id.nunique():,} docs; {len(RULES)} rules -> {OUT}")


if __name__ == "__main__":
    main()
