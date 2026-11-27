#!/usr/bin/env python
"""Scan Dolma .json.gz shards for every concept-phrase query, the bare noisy phrases and the
anchor lists, in one pass.

For each shard writes results/scan/<subset>/<shard>.jsonl (one row per matching document) and
<shard>.stats.json (document/character totals, peS2o fields-of-study and sources, arXiv years:
the denominators). Matching is whole-word (ASCII alphanumeric boundary) and
case-insensitive; the exact surface form is recorded so case-sensitive counts (only the
exact query forms) can be recovered. Safe to re-run: a shard with a finished stats file is skipped.

Usage: scan_shards.py SHARD [SHARD ...] [--out-dir results/scan] [--max-docs N]
"""
import argparse
import gzip
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


from config.anchors import ANCHORS  # noqa: E402
from config.refinements import REFINEMENTS  # noqa: E402
from src.match import automaton, iter_matches, lower_same_len  # noqa: E402,F401
from src.variants import iter_variants  # noqa: E402

CTX = 300   # characters of context kept each side of the first match of each label


def build_patterns():
    """lower-cased literal -> list of (group, label, family, exact_queries_for_case_sensitive)."""
    pats = defaultdict(list)
    by_lit = defaultdict(lambda: {"queries": set()})
    for v in iter_variants():
        key = ("phrase", v["phrase"], v["family"])
        d = by_lit[(v["query"].lower(), key)]
        d["queries"].add(v["query"])
    for (lit, key), d in by_lit.items():
        pats[lit].append(key + (frozenset(d["queries"]),))
    for bare in REFINEMENTS:                       # bare noisy phrases, for recall / precision checks
        pats[bare.lower()].append(("bare", bare, "", frozenset()))
    for group, items in ANCHORS.items():
        for a in items:
            pats[a.lower()].append(("anchor", a, group, frozenset([a])))
    return automaton(pats)


def scan_text(A, text):
    """-> {(group,label,family): {"n": int, "n_cs": int, "forms": Counter, "ctx": str}}"""
    hits = {}
    for start, end_x, surface, entries in iter_matches(A, text):
        end = end_x - 1
        for group, label, fam, exact in entries:
            k = (group, label, fam)
            h = hits.get(k)
            if h is None:
                a, b = max(0, start - CTX), min(len(text), end + 1 + CTX)
                h = hits[k] = {"n": 0, "n_cs": 0, "forms": Counter(),
                               "ctx": text[a:start] + "«" + surface + "»" + text[end + 1:b]}
            h["n"] += 1
            h["forms"][surface] += 1
            if surface in exact:
                h["n_cs"] += 1
    return hits


def doc_fields(rec, subset):
    m = rec.get("metadata") or {}
    out = {"id": rec.get("id"), "subset": subset, "source": rec.get("source"),
           "created": rec.get("created"), "n_chars": len(rec.get("text") or "")}
    if "arxiv" in subset:
        out.update(arxiv_id=m.get("arxiv_id"), yymm=m.get("yymm"), url=m.get("url"))
    else:
        out.update(s2_id=rec.get("id"), title=m.get("title"), year=m.get("year"),
                   s2fos=m.get("s2fieldsofstudy") or [], extfos=m.get("extfieldsofstudy") or [],
                   s2_sources=m.get("sources") or [])
    return out


def scan_shard(A, path, out_dir, max_docs=None):
    path = Path(path)
    subset = path.parent.name
    od = Path(out_dir) / subset
    od.mkdir(parents=True, exist_ok=True)
    stem = path.name.replace(".json.gz", "")
    stats_f, rows_f = od / f"{stem}.stats.json", od / f"{stem}.jsonl"
    if stats_f.exists() and max_docs is None:
        print(f"skip {path.name} (done)")
        return
    t0 = time.time()
    st = {"shard": path.name, "subset": subset, "n_docs": 0, "n_chars": 0, "n_matched_docs": 0,
          "fos": Counter(), "s2_sources": Counter(), "year": Counter(), "cs_docs": 0}
    tmp = rows_f.with_suffix(".jsonl.tmp")
    with gzip.open(path, "rt", encoding="utf-8") as f, open(tmp, "w") as out:
        for line in f:
            rec = json.loads(line)
            text = rec.get("text") or ""
            st["n_docs"] += 1
            st["n_chars"] += len(text)
            d = doc_fields(rec, subset)
            if "arxiv" in subset:
                st["year"]["20" + d["yymm"][:2] if d.get("yymm") else "?"] += 1
            else:
                st["year"][str(d.get("year"))] += 1
                for x in d["s2fos"]:
                    st["fos"][x] += 1
                if "Computer Science" in d["s2fos"] or "Computer Science" in d["extfos"]:
                    st["cs_docs"] += 1
                for x in d["s2_sources"]:
                    st["s2_sources"][x] += 1
            hits = scan_text(A, text)
            if hits:
                st["n_matched_docs"] += 1
                d["hits"] = [{"group": g, "label": l, "family": fam, "n": h["n"], "n_cs": h["n_cs"],
                              "forms": dict(h["forms"]), "ctx": h["ctx"]}
                             for (g, l, fam), h in hits.items()]
                out.write(json.dumps(d) + "\n")
            if max_docs and st["n_docs"] >= max_docs:
                break
    tmp.replace(rows_f)
    st["seconds"] = round(time.time() - t0, 1)
    stats_f.write_text(json.dumps(st, indent=1))
    print(f"{path.name}: {st['n_docs']:,} docs, {st['n_chars'] / 1e9:.2f} G chars, "
          f"{st['n_matched_docs']:,} matched, {st['seconds']} s", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shards", nargs="+")
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "scan"))
    ap.add_argument("--max-docs", type=int, help="test mode: stop after N docs (stats not final)")
    args = ap.parse_args()
    A = build_patterns()
    for s in args.shards:
        scan_shard(A, s, args.out_dir, args.max_docs)


if __name__ == "__main__":
    main()
