#!/usr/bin/env bash
# Concatenate per-shard candidate parts into data/candidates/<subset>.jsonl.gz (gzip members
# concatenate validly), check row counts against the scan, then remove the parts.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; C="$ROOT/data/candidates"
for s in redpajama-arxiv pes2o; do
  n_parts=$(ls "$C/parts/$s"/*.jsonl.gz | wc -l)
  cat $(ls "$C/parts/$s"/*.jsonl.gz | sort) > "$C/$s.jsonl.gz"
  got=$(zcat "$C/$s.jsonl.gz" | wc -l); want=$(cat "$ROOT"/results/scan/$s/*.jsonl | wc -l)
  echo "$s: $n_parts parts, $got docs (scan: $want)"
  [ "$got" = "$want" ] || { echo "count mismatch, keeping parts"; exit 1; }
done
rm -r "$C/parts"; ls -la "$C"
