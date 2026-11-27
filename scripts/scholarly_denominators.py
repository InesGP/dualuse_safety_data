#!/usr/bin/env python
"""Denominators for the AI-safety rates (results/final/denominators.csv).

  D1 total corpus documents  : Dolma v1.7 card total (config/dolma_v1_7_source_stats.csv)
  D2 total scholarly documents: unique academic records in Dolma's scholarly subsets,
       arXiv (RedPajama) + peS2o - papers present in both. Within a subset ids are unique
       (arXiv id / Semantic Scholar corpusId); across subsets an arXiv paper and its peS2o copy are
       matched through Semantic Scholar, which resolves arXiv ids, DOIs and titles to one corpusId
       (= peS2o document id). The overlap is estimated from a uniform random sample of arXiv
       documents (Wilson 95% interval), because mapping all 1.55M ids is not needed for a rate.
  D3 total scholarly tokens  : OLMo tokens of the unique scholarly documents = Dolma's reported
       arXiv + peS2o OLMo tokens - tokens of the duplicate peS2o copies (the arXiv copy is kept,
       as in the numerators). Duplicate tokens = estimated overlap x mean OLMo tokens of the sampled
       duplicate peS2o copies (characters x peS2o tokens-per-character from the Dolma totals).

Needs data/ids/<subset>/*.tsv.gz (scripts/ids_array.sbatch). Run on the login node (S2 API).
"""
import gzip
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from fetch_arxiv_meta import get  # noqa: E402
from src.stats import wilson  # noqa: E402

IDS = ROOT / "data" / "ids"
OUT = ROOT / "results" / "final"
SAMPLE = ROOT / "data" / "arxiv_meta" / "s2_random_sample.jsonl"
N_SAMPLE = 5000


def read_ids(subset):
    parts = sorted((IDS / subset).glob("*.tsv.gz"))
    df = pd.concat([pd.read_csv(p, sep="\t", header=None, names=["id", "arxiv_id", "n_chars"],
                                dtype={"id": str, "arxiv_id": str}) for p in parts])
    return df, len(parts)


def s2_lookup(arxiv_ids):
    done = {}
    if SAMPLE.exists():
        for line in open(SAMPLE):
            r = json.loads(line)
            done[r["arxiv_id"]] = r
    todo = [a for a in arxiv_ids if a not in done]
    url = "https://api.semanticscholar.org/graph/v1/paper/batch?fields=corpusId,title,externalIds"
    with open(SAMPLE, "a") as out:
        for k in range(0, len(todo), 500):
            chunk = todo[k:k + 500]
            res = json.loads(get(url, json.dumps({"ids": [f"ARXIV:{a}" for a in chunk]}).encode()))
            for a, r in zip(chunk, res):
                rec = {"arxiv_id": a, "corpusId": (r or {}).get("corpusId"),
                       "doi": ((r or {}).get("externalIds") or {}).get("DOI")}
                done[a] = rec
                out.write(json.dumps(rec) + "\n")
            out.flush()
            print(f"  S2 sample {k + len(chunk)}/{len(todo)}", flush=True)
            time.sleep(3)
    return done


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    stats = pd.read_csv(ROOT / "config" / "dolma_v1_7_source_stats.csv").set_index("source")
    corpus_docs = stats.loc["TOTAL", "documents_millions"] * 1e6
    tok_ax = stats.loc["arXiv (RedPajama v1)", "olmo_tokens_billions"] * 1e9
    tok_pe = stats.loc["Semantic Scholar (S2ORC & S2AG; peS2o)", "olmo_tokens_billions"] * 1e9

    ax, nax = read_ids("redpajama-arxiv")
    pe, npe = read_ids("pes2o")
    assert nax == 100 and npe == 26, (nax, npe)
    n_ax, n_pe = len(ax), len(pe)
    ax_unique = ax.arxiv_id.nunique()
    pe_unique = pe.id.nunique()
    chars_ax, chars_pe = int(ax.n_chars.sum()), int(pe.n_chars.sum())
    print(f"arXiv {n_ax:,} docs ({ax_unique:,} unique arXiv ids), peS2o {n_pe:,} ({pe_unique:,} unique)")

    pe_ids = np.sort(pe.id.astype(np.int64).values)
    rng = random.Random(0)
    sample = rng.sample(sorted(ax.arxiv_id.dropna().unique()), N_SAMPLE)
    s2 = s2_lookup(sample)
    cid = pd.Series({a: s2[a]["corpusId"] for a in sample}, dtype="float")
    found = cid.dropna().astype(np.int64)
    pos = np.searchsorted(pe_ids, found.values)
    inpe = (pos < len(pe_ids)) & (pe_ids[np.minimum(pos, len(pe_ids) - 1)] == found.values)
    dup_cids = set(found.values[inpe].tolist())
    k = int(inpe.sum())
    p, lo, hi = wilson(k, N_SAMPLE)
    pe_by_id = pe.set_index(pe.id.astype(np.int64)).n_chars
    dup_chars = pe_by_id.loc[sorted(dup_cids)]
    tpc_pe = tok_pe / chars_pe
    mean_dup_tok = float(dup_chars.mean() * tpc_pe) if len(dup_chars) else 0.0
    print(f"sample {N_SAMPLE}: {cid.notna().sum()} resolved by S2, {k} have a peS2o copy "
          f"-> overlap {p:.3f} ({lo:.3f}-{hi:.3f}); mean duplicate peS2o copy {mean_dup_tok:,.0f} tokens")

    def d2(r):
        return n_ax + n_pe - r * ax_unique

    def d3(r):
        return tok_ax + tok_pe - r * ax_unique * mean_dup_tok

    rows = [
        {"denominator": "D1 total corpus documents", "value": corpus_docs, "lo": corpus_docs,
         "hi": corpus_docs, "unit": "documents",
         "source": "Dolma v1.7 dataset card (all 15 sources)"},
        {"denominator": "D2 total scholarly documents", "value": d2(p), "lo": d2(hi), "hi": d2(lo),
         "unit": "documents",
         "source": f"arXiv {n_ax:,} + peS2o {n_pe:,} - estimated overlap {p:.3f} x {ax_unique:,} arXiv papers"},
        {"denominator": "D3 total scholarly tokens", "value": d3(p), "lo": d3(hi), "hi": d3(lo),
         "unit": "OLMo tokens",
         "source": f"Dolma OLMo tokens arXiv {tok_ax / 1e9:.1f}B + peS2o {tok_pe / 1e9:.1f}B - duplicate peS2o copies"},
    ]
    pd.DataFrame(rows).to_csv(OUT / "denominators.csv", index=False)
    detail = {"arxiv_docs": n_ax, "arxiv_unique_ids": int(ax_unique), "pes2o_docs": n_pe,
              "pes2o_unique_ids": int(pe_unique), "arxiv_chars": chars_ax, "pes2o_chars": chars_pe,
              "arxiv_olmo_tokens_reported": tok_ax, "pes2o_olmo_tokens_reported": tok_pe,
              "arxiv_tokens_per_char": tok_ax / chars_ax, "pes2o_tokens_per_char": tpc_pe,
              "overlap_sample_n": N_SAMPLE, "overlap_sample_resolved_by_s2": int(cid.notna().sum()),
              "overlap_sample_in_pes2o": k, "overlap_rate": p, "overlap_rate_lo": lo,
              "overlap_rate_hi": hi, "overlap_docs_est": p * ax_unique,
              "mean_duplicate_pes2o_tokens": mean_dup_tok}
    (OUT / "denominators_detail.json").write_text(json.dumps(detail, indent=1))
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
