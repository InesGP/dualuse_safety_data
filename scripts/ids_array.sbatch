#!/bin/bash
# Write id + text length of every document in every downloaded shard: one task per shard.
#   source .env && sbatch scripts/ids_array.sbatch    (Slurm account from SBATCH_ACCOUNT, see .env.example)
#SBATCH --job-name=dolma_ids
#SBATCH --array=0-125%60
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=01:00:00
#SBATCH --output=results/scan/logs/ids_%A_%a.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
module load python/3.11.5 >/dev/null 2>&1 || true
source env/bin/activate
mapfile -t SHARDS < <(ls data/dolma_v1_7/redpajama-arxiv/*.json.gz data/dolma_v1_7/pes2o/*.json.gz | sort)
python scripts/extract_ids.py "${SHARDS[$SLURM_ARRAY_TASK_ID]}"
