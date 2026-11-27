#!/usr/bin/env python
"""Draw a review sample for one family, weighted toward boundary cases the filters are unsure
about, excluding documents already in results/filters/dev_labels.csv.

Strata (per (doc, phrase) row, using the rules in config/chosen_rules.json + global exclusions):
  A  tier 3 kept, phrase with dev tier-3 precision < 0.8   (possible false positives)
  B  tier 2 kept, tier 3 dropped, but >= 1 safety term      (possible missed AI safety)
  C  tier 1 only (dropped as not AI) but >= 1 AI term        (possible missed AI)
  D  tier 3 kept, high-precision phrase                     (calibration)
Writes results/filters/review_<family>.csv with title, abstract/opening, phrase context and empty
claude_label / your_label columns.

usage: env/bin/python scripts/make_review_sample.py behavioral_evaluations --n 50
"""
import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from config.filters import load_chosen_rules  # noqa: E402
from filter_candidates import CAND, OUT, RULES, excluded, load_features  # noqa: E402

SHARE = {"A": 0.35, "B": 0.30, "C": 0.20, "D": 0.15}


def tiers(f):
    ch = load_chosen_rules()
    d = ch["_default"]
    f["tier2"] = f["tier3"] = False
    for ph, idx in f.groupby("phrase").groups.items():
        c, s = ch.get(ph, d), f.loc[idx]
        k2 = RULES[c["tier2"]](s) & ~excluded(s, "tier2")
        k3 = k2 & RULES[c["tier3"]](s) & ~excluded(s, "tier3")
        f.loc[idx, "tier2"], f.loc[idx, "tier3"] = k2.values, k3.values
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("family")
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    f = tiers(load_features())
    f = f[f.family == a.family].copy()
    f["key"] = f.arxiv_id.where(f.subset != "pes2o", f.doc_id).astype(str)
    dev = pd.read_csv(OUT / "dev_labels.csv", dtype={"doc_id": str})
    seen_keys = set(f[f.key.isin(set(dev.doc_id))].doc_key)       # incl. arXiv/peS2o twins
    for prev in OUT.glob("review_*.csv"):                           # and earlier review sheets
        if prev.name != f"review_{a.family}.csv":
            seen_keys |= set(f[f.key.isin(set(pd.read_csv(prev, dtype={"doc_id": str}).doc_id))].doc_key)
    f = f[~f.doc_key.isin(seen_keys)]
    pt = pd.read_csv(OUT / "phrase_tiers.csv").set_index("phrase")
    prec = f.phrase.map(pt.dev_prec_tier3).fillna(0)

    strata = {"A": f[f.tier3 & (prec < 0.8)], "B": f[f.tier2 & ~f.tier3 & (f.n_safety >= 1)],
              "C": f[~f.tier2 & (f.n_ai >= 1)], "D": f[f.tier3 & (prec >= 0.8)]}
    picks, used = [], set()
    for s, share in SHARE.items():
        g = strata[s][~strata[s].doc_key.isin(used)].drop_duplicates("doc_key")  # one copy per paper
        k = min(len(g), round(a.n * share))
        # spread over phrases: sample with weight 1/sqrt(phrase size) so small phrases appear
        w = 1 / g.groupby("phrase").phrase.transform("size") ** 0.5
        u = pd.Series(np.random.default_rng(a.seed).random(len(g)), index=g.index)
        g = g.loc[(u ** (1 / w)).nlargest(k).index]     # weighted sampling w/o replacement
        used |= set(g.doc_key)
        picks.append(g.assign(stratum=s))
    p = pd.concat(picks)

    want = set(zip(p.subset, p.doc_id.astype(str)))
    meta = {}
    for fn in sorted(CAND.glob("*.jsonl.gz")):
        with gzip.open(fn, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if (r["subset"], str(r["id"])) in want:
                    m = r.get("meta") or {}
                    opening = m.get("abstract") or r["text"][:1200]
                    meta[(r["subset"], str(r["id"]))] = (m.get("title") or m.get("url") or "",
                                                          m.get("year") or m.get("yymm") or "",
                                                          " ".join(str(opening).split())[:1200])
    ctx = {}
    for sf in (ROOT / "results" / "scan").glob("*/*.jsonl"):
        for line in open(sf):
            d = json.loads(line)
            if (d["subset"], str(d["id"])) not in want:
                continue
            for h in d["hits"]:
                if h["group"] == "phrase":
                    ctx[(d["subset"], str(d["id"]), h["label"])] = " ".join(h["ctx"].split())

    rows = []
    for i, (_, r) in enumerate(p.iterrows()):
        t, y, op = meta.get((r.subset, str(r.doc_id)), ("", "", ""))
        rows.append({"rev_id": f"{a.family[:3]}{i + 1:03d}", "stratum": r.stratum, "phrase": r.phrase,
                     "subset": r.subset, "doc_id": r.key, "title": t, "year": y,
                     "filter_tier": 3 if r.tier3 else 2 if r.tier2 else 1,
                     "n_ai": r.n_ai, "n_safety": r.n_safety, "cs": r.cs,
                     "context": ctx.get((r.subset, str(r.doc_id), r.phrase), ""), "opening": op,
                     "claude_label": "", "unsure": "", "reason": "", "your_label": "", "rule_note": ""})
    out = OUT / f"review_{a.family}.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(pd.DataFrame(rows).groupby(["stratum", "phrase"]).size().to_string())
    print(f"{len(rows)} rows -> {out}")


if __name__ == "__main__":
    main()
