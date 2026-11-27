#!/bin/bash
# Extract matched documents' full text from every shard: one array task per shard.
#   source .env && sbatch scripts/extract_array.sbatch    (Slurm account from SBATCH_ACCOUNT, see .env.example)
#SBATCH --job-name=dolma_extract
#SBATCH --array=0-125%60
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=01:00:00
#SBATCH --output=results/scan/logs/extract_%A_%a.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
module load python/3.11.5 >/dev/null 2>&1 || true
source env/bin/activate
mapfile -t SHARDS < <(ls data/dolma_v1_7/redpajama-arxiv/*.json.gz data/dolma_v1_7/pes2o/*.json.gz | sort)
python scripts/extract_candidates.py "${SHARDS[$SLURM_ARRAY_TASK_ID]}"
