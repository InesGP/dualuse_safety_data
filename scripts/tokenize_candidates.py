#!/usr/bin/env python
"""OLMo token counts for every matched document (numerators of the scholarly-token rate).

Uses the OLMo 1.7 (0424) tokenizer saved in data/tokenizer/ — the tokenizer behind Dolma v1.7's
reported "OLMo tokens", so numerator and denominator token counts are consistent.
Writes data/candidates/tokens.csv.gz: subset, id, n_chars, n_tokens.
"""
import csv
import gzip
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("RAYON_NUM_THREADS", os.environ.get("SLURM_CPUS_PER_TASK", "4"))
from tokenizers import Tokenizer  # noqa: E402

TOK = ROOT / "data" / "tokenizer" / "olmo-0424-tokenizer.json"


def main():
    tok = Tokenizer.from_file(str(TOK))
    out = ROOT / "data" / "candidates" / "tokens.csv.gz"
    n = 0
    with gzip.open(out, "wt", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["subset", "id", "n_chars", "n_tokens"])
        for f in sorted((ROOT / "data" / "candidates").glob("*.jsonl.gz")):
            batch = []
            def flush():
                enc = tok.encode_batch([b[2] for b in batch], add_special_tokens=False)
                for (s, i, t), e in zip(batch, enc):
                    w.writerow([s, i, len(t), len(e.ids)])
                batch.clear()
            with gzip.open(f, "rt", encoding="utf-8") as g:
                for line in g:
                    r = json.loads(line)
                    batch.append((r["subset"], r["id"], r["text"]))
                    n += 1
                    if len(batch) == 256:
                        flush()
            if batch:
                flush()
            print(f"{f.name}: {n:,} docs tokenized", flush=True)
    print(f"-> {out}")


if __name__ == "__main__":
    sys.exit(main())
