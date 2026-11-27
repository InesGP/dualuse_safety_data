#!/usr/bin/env python
"""Fetch metadata for every matched arXiv paper (arxiv ids in results/filters/features.csv.gz):
  - arXiv API (export.arxiv.org): title, primary category, all categories
  - Semantic Scholar batch API: corpusId (= peS2o document id), title, fieldsOfStudy
Both are free and unauthenticated; requests are throttled (arXiv asks for >= 3 s between calls).
Results are cached in data/arxiv_meta/{arxiv,s2}.jsonl; rerunning only fetches missing ids.
Run on the login node (compute nodes have no internet).
"""
import gzip
import json
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "arxiv_meta"
UA = {"User-Agent": "dolma-safety-count/0.1 (research script)"}
ATOM = "{http://www.w3.org/2005/Atom}"
ARX = "{http://arxiv.org/schemas/atom}"


def ids():
    import pandas as pd
    f = pd.read_csv(ROOT / "results" / "filters" / "features.csv.gz", usecols=["arxiv_id", "subset"],
                    dtype={"arxiv_id": str})
    return sorted(set(f[f.subset != "pes2o"].arxiv_id.dropna()))


def done(path, key):
    if not path.exists():
        return set()
    return {json.loads(l)[key] for l in open(path)}


def get(url, data=None, tries=8):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={**UA, **({"Content-Type": "application/json"} if data else {})})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # 429 / 5xx / timeouts: back off
            wait = min(120, 5 * 2 ** i)
            print(f"  {type(e).__name__}: {e}; retry in {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"gave up on {url[:120]}")


def fetch_arxiv(all_ids, batch=200):
    path = OUT / "arxiv.jsonl"
    todo = [i for i in all_ids if i not in done(path, "arxiv_id")]
    print(f"arXiv API: {len(todo)} ids to fetch", flush=True)
    with open(path, "a") as out:
        for k in range(0, len(todo), batch):
            chunk = todo[k:k + batch]
            q = urllib.parse.urlencode({"id_list": ",".join(chunk), "max_results": len(chunk)})
            root = ET.fromstring(get(f"https://export.arxiv.org/api/query?{q}"))
            got = set()
            for e in root.findall(f"{ATOM}entry"):
                aid = e.findtext(f"{ATOM}id", "").split("/abs/")[-1]
                aid = aid.rsplit("v", 1)[0] if aid[-1:].isdigit() and "v" in aid else aid
                prim = e.find(f"{ARX}primary_category")
                cats = [c.get("term") for c in e.findall(f"{ATOM}category")]
                rec = {"arxiv_id": aid, "title": " ".join((e.findtext(f"{ATOM}title") or "").split()),
                       "primary_category": prim.get("term") if prim is not None else None,
                       "categories": cats}
                got.add(aid)
                out.write(json.dumps(rec) + "\n")
            for aid in chunk:                       # record misses so reruns don't refetch
                if aid not in got:
                    out.write(json.dumps({"arxiv_id": aid, "missing": True}) + "\n")
            out.flush()
            print(f"  arXiv {k + len(chunk)}/{len(todo)}", flush=True)
            time.sleep(3.5)


def fetch_s2(all_ids, batch=500):
    path = OUT / "s2.jsonl"
    todo = [i for i in all_ids if i not in done(path, "arxiv_id")]
    print(f"Semantic Scholar: {len(todo)} ids to fetch", flush=True)
    url = ("https://api.semanticscholar.org/graph/v1/paper/batch?"
           "fields=corpusId,title,fieldsOfStudy,s2FieldsOfStudy,externalIds")
    with open(path, "a") as out:
        for k in range(0, len(todo), batch):
            chunk = todo[k:k + batch]
            res = json.loads(get(url, json.dumps({"ids": [f"ARXIV:{i}" for i in chunk]}).encode()))
            for aid, r in zip(chunk, res):
                rec = {"arxiv_id": aid, "missing": r is None}
                if r:
                    rec.update({"corpusId": r.get("corpusId"), "title": r.get("title"),
                                "fieldsOfStudy": r.get("fieldsOfStudy"),
                                "s2FieldsOfStudy": sorted({x["category"] for x in r.get("s2FieldsOfStudy") or []})})
                out.write(json.dumps(rec) + "\n")
            out.flush()
            print(f"  S2 {k + len(chunk)}/{len(todo)}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    a = ids()
    which = sys.argv[1:] or ["s2", "arxiv"]
    if "s2" in which:
        fetch_s2(a)
    if "arxiv" in which:
        fetch_arxiv(a)
    print("done")
