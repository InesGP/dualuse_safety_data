#!/usr/bin/env python
"""Write every document's id and text length for one Dolma shard (denominator de-duplication).

  data/ids/<subset>/<shard>.tsv.gz  columns: id, arxiv_id (arXiv shards only), n_chars
usage: python scripts/extract_ids.py data/dolma_v1_7/pes2o/pes2o-0000.json.gz
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(path):
    path = Path(path)
    subset = path.parent.name
    out = ROOT / "data" / "ids" / subset / (path.name.replace(".json.gz", "") + ".tsv.gz")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    n = 0
    with gzip.open(path, "rt", encoding="utf-8") as fh, gzip.open(tmp, "wt") as w:
        for line in fh:
            r = json.loads(line)
            aid = (r.get("metadata") or {}).get("arxiv_id") or ""
            w.write(f"{r['id']}\t{aid}\t{len(r.get('text') or '')}\n")
            n += 1
    tmp.rename(out)
    print(f"{path.name}: {n:,} docs -> {out}")


if __name__ == "__main__":
    main(sys.argv[1])
