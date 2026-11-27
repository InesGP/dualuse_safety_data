#!/usr/bin/env python
"""Unique-document counts for the anchors and bare noisy phrases found by scan_shards.py.

Anchors (config/anchors.py: canonical AI-safety papers, organisations, authors) are counted
case-sensitively; bare phrases (config/refinements.py) case-insensitively. Neither is part of
the concept-family counts, which come from scripts/family_tiers.py. Unique document = arXiv id
(arXiv subset) or S2 corpus id (peS2o); `pes2o_cs_docs` = peS2o documents tagged Computer
Science, `pes2o_pubmed_docs` = peS2o documents listing a PubMed source.

Outputs in results/scan_summary/: anchor_docs.csv, bare_docs.csv.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PUBMED_SOURCES = {"Medline", "PubMed", "PubMedCentral", "PMC"}


def doc_key(d):
    return ("arxiv", d.get("arxiv_id") or d["id"]) if "arxiv" in d["subset"] else ("s2", d["id"])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scan-dir", default=str(ROOT / "results" / "scan"))
    ap.add_argument("--out-dir", default=str(ROOT / "results" / "scan_summary"))
    args = ap.parse_args()
    sd, od = Path(args.scan_dir), Path(args.out_dir)
    od.mkdir(parents=True, exist_ok=True)

    docs = {}
    anchor_docs = defaultdict(set)
    bare_docs = defaultdict(set)
    for f in sorted(sd.glob("*/*.jsonl")):
        for line in open(f):
            d = json.loads(line)
            k = doc_key(d)
            docs.setdefault(k, {kk: d.get(kk) for kk in ("s2fos", "extfos", "s2_sources")})
            for h in d["hits"]:
                if h["group"] == "anchor" and h["n_cs"]:
                    anchor_docs[(h["family"], h["label"])].add(k)
                elif h["group"] == "bare":
                    bare_docs[h["label"]].add(k)

    def split(keys):
        a = [k for k in keys if k[0] == "arxiv"]
        s = [k for k in keys if k[0] == "s2"]
        cs = [k for k in s if "Computer Science" in (docs[k]["s2fos"] or []) + (docs[k]["extfos"] or [])]
        pm = [k for k in s if PUBMED_SOURCES & set(docs[k]["s2_sources"] or [])]
        return {"docs": len(keys), "arxiv_docs": len(a), "pes2o_docs": len(s),
                "pes2o_cs_docs": len(cs), "pes2o_pubmed_docs": len(pm)}

    an = pd.DataFrame([{"group": g, "anchor": a, **split(v)} for (g, a), v in sorted(anchor_docs.items())])
    ba = pd.DataFrame([{"bare_phrase": b, **split(v)} for b, v in sorted(bare_docs.items())])
    an.to_csv(od / "anchor_docs.csv", index=False)
    ba.to_csv(od / "bare_docs.csv", index=False)
    print(an.to_string(index=False))
    print(ba.to_string(index=False))
    print(f"wrote {od}")


if __name__ == "__main__":
    main()
