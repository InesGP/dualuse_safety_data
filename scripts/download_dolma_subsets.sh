#!/usr/bin/env bash
# Download Dolma v1.7 subsets (default: redpajama-arxiv and pes2o) into data/dolma_v1_7/<subset>/,
# resumable (wget -c), N parallel streams, then verify size against Content-Length and gzip -t.
# Usage: scripts/download_dolma_subsets.sh [subset ...]   (e.g. add proof_pile_2-algebraic_stack)
# Run on a login node (compute nodes have no internet), detached:
#   setsid nohup scripts/download_dolma_subsets.sh > data/download.log 2>&1 < /dev/null &
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LIST_URL="https://huggingface.co/datasets/allenai/dolma/resolve/main/urls/v1_7.txt"
DEST="$ROOT/data/dolma_v1_7"
JOBS="${JOBS:-4}"
SUBSETS=("$@"); [ ${#SUBSETS[@]} -eq 0 ] && SUBSETS=(redpajama-arxiv pes2o)
mkdir -p "$DEST"
[ -s "$DEST/v1_7_urls.txt" ] || curl -sfL --retry 5 "$LIST_URL" -o "$DEST/v1_7_urls.txt"

fetch() {   # url dest_dir
  local u="$1" d="$2" f="$2/$(basename "$1")" want have
  want=$(curl -sfIL --retry 5 "$u" | grep -i '^content-length' | tail -1 | tr -d '\r' | awk '{print $2}')
  have=$(stat -c %s "$f" 2>/dev/null || echo 0)
  if [ "$have" != "$want" ]; then
    wget -q -c --tries=10 --waitretry=30 -O "$f" "$u" || { echo "FAIL download $u"; return 0; }
    have=$(stat -c %s "$f")
  fi
  if [ "$have" != "$want" ]; then echo "FAIL size $f have=$have want=$want"; return 0; fi
  if gzip -t "$f" 2>/dev/null; then echo "OK $f $have"; else echo "FAIL gzip $f"; fi
}
export -f fetch

for s in "${SUBSETS[@]}"; do
  mkdir -p "$DEST/$s"
  n=$(grep -c "/dolma-v1_7/$s/" "$DEST/v1_7_urls.txt" || true)
  echo "== $s: $n files -> $DEST/$s ($(date))"
  grep "/dolma-v1_7/$s/" "$DEST/v1_7_urls.txt" | xargs -P "$JOBS" -I{} bash -c 'fetch "$1" "$2"' _ {} "$DEST/$s"
done
echo "== done $(date)"
grep -q FAIL "$0.log" 2>/dev/null || true
