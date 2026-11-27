#!/usr/bin/env python
"""Copy the full text of every document the scan matched (results/scan/<subset>/<shard>.jsonl)
out of its Dolma shard, so filter experiments never touch the 132 GB of shards again.

Usage: extract_candidates.py SHARD [SHARD ...]
Writes data/candidates/parts/<subset>/<shard>.jsonl.gz; merge with scripts/merge_candidates.sh.
Each row: id, subset, shard, n_chars, meta {title, abstract, year|yymm, arxiv_id, url, s2fos,
extfos, sources}, text. Skips a shard whose part file already exists.
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
META_KEYS = ("title", "abstract", "year", "yymm", "arxiv_id", "url", "s2fieldsofstudy",
             "extfieldsofstudy", "sources")


def main(shards):
    for s in shards:
        p = Path(s)
        subset, stem = p.parent.name, p.name.replace(".json.gz", "")
        want = {json.loads(l)["id"] for l in open(ROOT / "results/scan" / subset / f"{stem}.jsonl")}
        out = ROOT / "data/candidates/parts" / subset / f"{stem}.jsonl.gz"
        if out.exists():
            print(f"skip {p.name}")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp, found = out.with_suffix(".tmp"), 0
        with gzip.open(p, "rt", encoding="utf-8") as f, gzip.open(tmp, "wt", encoding="utf-8") as o:
            for line in f:
                r = json.loads(line)
                if r.get("id") not in want:
                    continue
                m = r.get("metadata") or {}
                text = r.get("text") or ""
                o.write(json.dumps({"id": r["id"], "subset": subset, "shard": p.name,
                                    "n_chars": len(text),
                                    "meta": {k: m[k] for k in META_KEYS if k in m},
                                    "text": text}) + "\n")
                found += 1
        tmp.replace(out)
        print(f"{p.name}: {found}/{len(want)} docs", flush=True)
        if found != len(want):
            print(f"WARNING {p.name}: {len(want) - found} scanned ids not found", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
