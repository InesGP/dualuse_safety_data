#!/bin/bash
# OLMo-tokenize every matched candidate document (58,538 docs, ~2.0 G characters).
#   source .env && sbatch scripts/tokenize_candidates.sbatch    (Slurm account from SBATCH_ACCOUNT, see .env.example)
#SBATCH --job-name=dolma_tok
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=results/scan/logs/tokenize_%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
module load python/3.11.5 >/dev/null 2>&1 || true
source env/bin/activate
export HF_HUB_OFFLINE=1
python scripts/tokenize_candidates.py
