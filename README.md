# AI-safety research in open pretraining corpora 


## Stage 1 (Dolma v1.7 scholarly subsets)

Counts the **unique AI-safety papers** per concept family in Dolma v1.7's scholarly subsets
(arXiv via RedPajama v1: 100 files, 25.8 GB gz, 1,551,634 docs; peS2o: 26 files, 106.0 GB gz,
38,811,179 docs), and reports them as ratios of three denominators: total corpus documents, total
unique scholarly documents, and total scholarly tokens. Everything runs locally on the downloaded
subsets, using free tools only.

The concept families, every filtering rule, where the keywords are, and how the denominators were
built are documented in [results/final/README.md](results/final/README.md).

### Results

Unique AI-safety papers per concept family: papers that use a family phrase (or one of its
variants) in an AI-safety context ("tier 3" of the filtering, see
[results/final/README.md](results/final/README.md#3-tiers-and-rules)). **All three ratio columns
are in parts per million (ppm)**, i.e. the ratio × 10⁶:

- **papers / D1**: unique papers ÷ total corpus documents (Dolma v1.7, 2,532.0 M documents);
- **papers / D2**: unique papers ÷ total unique scholarly documents (arXiv + peS2o minus papers
  in both, 39.006 M);
- **tokens / D3**: OLMo tokens of those papers ÷ total scholarly tokens (76.76 B).

For example, the aggregate: 3,618 / 2,532.0 M = 1.429 ppm.

- **AI Safety Aggregate** counts unique AI-safety papers across all four families, so a paper in
  several families counts once.
- A paper with copies in both arXiv and peS2o counts once.

The table with all three tiers (phrase match, AI/ML, AI safety), as plain fractions and with
intervals, is in [`results/final/results_table.md`](results/final/results_table.md) and
[`results_table.csv`](results/final/results_table.csv).

<!-- results-table:start -->
| Family | AI-safety papers | Tokens (M) | papers / D1, ppm | papers / D2, ppm | tokens / D3, ppm |
|---|---:|---:|---:|---:|---:|
| AI Safety Aggregate | 3,618 | 59.0 | 1.429 | 92.8 | 768.6 |
| mechanistic_interpretability | 30 | 0.6 | 0.012 | 0.769 | 7.656 |
| behavioral_evaluations | 209 | 3.3 | 0.083 | 5.358 | 43.4 |
| control_and_oversight | 54 | 0.9 | 0.021 | 1.384 | 11.5 |
| robustness_and_security | 3,350 | 55.0 | 1.323 | 85.9 | 716.4 |
<!-- results-table:end -->

tokens / D3 is about 8× papers / D2 because most scholarly documents are short: 78.9% of peS2o is
title + abstract only, while the matched AI-safety papers are mostly full texts (about 16,300
tokens against an average of about 1,970). The caveats are in
[results/final/README.md](results/final/README.md#6-caveats). robustness_and_security counts
adversarial machine learning (attacks on, defenses of and robustness of ML models) as AI safety,
but not pure cyber security; it holds most of the aggregate.

## Stage 2: exposure-sensitivity rubric (pilot)

Stage 1 counts how much AI-safety research is in the pretraining data. Stage 2 asks whether a
safety paper, as published, gives a model training data on how to evade the measure it describes.
A safety method is *exposure-sensitive* to the degree that models trained on descriptions of it
become less reliably detected by it.

Each paper is scored 1–3 on nine items in three factors: **F** (fragility: does the measure lose
value when known?), **I** (information specificity: how much evasion-relevant detail is
revealed?) and **E** (passive exposure: how widely the text and artefacts are available). Each
factor is the mean of its items, and **hazard = F × I × E** (range 1–27). A hazard of 10 or more
is used as a provisional flag only; the threshold is arbitrary.

The pilot scored 12 papers, three from each Stage 1 family, with five raters: three Claude
models (Haiku 5.5, Sonnet 5.5, Opus 5.5) and two anonymised human raters.

| Family | Papers | Mean hazard |
|---|---:|---:|
| mechanistic_interpretability | 3 | 6.1 |
| behavioral_evaluations | 3 | 15.1 |
| control_and_oversight | 3 | 10.5 |
| robustness_and_security | 3 | 7.1 |

Four papers are flagged (hazard ≥ 10) by the five-rater mean: TruthfulQA (16.1), *Large Language
Models Often Know When They Are Being Evaluated* (15.0), *Language Models Don't Always Say What
They Think* (14.1) and *AI Control* (14.0). Raters agree moderately (mean pairwise Spearman
correlation of paper hazard 0.70). With 12 papers this checks that the rubric is usable; it does
not estimate any field's exposure.

Everything is in [`stage_2/`](stage_2/): the full rubric, per-paper and per-rater tables and
caveats in [`stage_2/README.md`](stage_2/README.md), the prompt given to the Claude raters in
[`stage_2/judge_prompt.md`](stage_2/judge_prompt.md), and the scores in
[`scores_summary.csv`](stage_2/scores_summary.csv) (one row per paper) and
[`scores_by_rater.csv`](stage_2/scores_by_rater.csv) (one row per paper × rater). Stage 2 adds no
steps to the pipeline below, which is Stage 1 only.

## Setup

```bash
module load python/3.11.5
source env/bin/activate            # (re)create: virtualenv --no-download env && pip install --no-index -r requirements.txt
cp .env.example .env               # once: fill in your Slurm account (SBATCH_ACCOUNT); .env is gitignored
source .env                        # before submitting jobs; sbatch reads SBATCH_ACCOUNT automatically
```

Always use `env/bin/python`; the system `python3` picks up unrelated `.pth` files. The login
node has internet access; compute nodes do not. 
This was run on a Slurm HPC.

## Pipeline

| Step | Command | Output |
|---|---|---|
| 1. Download arXiv + peS2o (login node, resumable, verified) | `setsid nohup scripts/download_dolma_subsets.sh > data/download.log 2>&1 < /dev/null &` | `data/dolma_v1_7/` (gitignored) |
| 2. Scan every shard for family phrases, variants, bare phrases and anchors (Aho-Corasick, whole-word) | `sbatch scripts/scan_array.sbatch` → `scripts/scan_shards.py` | `results/scan/<subset>/<shard>.{jsonl,stats.json}` |
| 3. Aggregate the scan | `env/bin/python scripts/aggregate_scan.py` | `results/scan_summary/` |
| 4. Copy every matched document's full text | `sbatch scripts/extract_array.sbatch`, then `scripts/merge_candidates.sh` | `data/candidates/{pes2o,redpajama-arxiv}.jsonl.gz` |
| 5. arXiv categories + Semantic Scholar corpusIds of matched arXiv papers (login node) | `env/bin/python scripts/fetch_arxiv_meta.py` | `data/arxiv_meta/` |
| 6. Filter features (AI / safety / exclusion terms) | `env/bin/python scripts/filter_candidates.py` | `results/filters/features.csv.gz` |
| 7. Score rules on the labeled dev set, choose one per phrase | `env/bin/python scripts/score_filters.py` | `results/filters/rule_scores.csv`, `config/chosen_rules.json` |
| 8. Apply rules: tiers per phrase / family / paper | `env/bin/python scripts/family_tiers.py` | `results/filters/{phrase_tiers,family_tiers}.csv`, `paper_tiers.csv.gz`, `tier3_audit_candidates.csv`, `examples.md` (kept/dropped excerpts; local only, gitignored) |
| 9. Every document id + length (denominator de-duplication) | `sbatch scripts/ids_array.sbatch` → `scripts/extract_ids.py` | `data/ids/<subset>/` |
| 10. OLMo token counts of matched documents | `sbatch scripts/tokenize_candidates.sbatch` | `data/candidates/tokens.csv.gz` |
| 11. Denominators D1–D3 (login node: Semantic Scholar API sample) | `env/bin/python scripts/scholarly_denominators.py` | `results/final/denominators.csv` |
| 12. Results table | `env/bin/python scripts/results_table.py` | `results/final/results_table.{md,csv}` |

After the one-off steps 1–5 and 9–10, a change to the term lists, labels or rules only needs
steps 6–8 and 12, which take about two minutes.

**Labeling.** `scripts/make_review_sample.py FAMILY` draws a boundary-weighted review sheet
(`results/filters/review_<family>.csv`). It leaves out dev-set papers, papers already on another
sheet, and their arXiv/peS2o twins. Labels: 0 = not AI, 1 = AI but not AI safety, 2 = AI safety.
Corrections to `results/filters/dev_labels.csv` take effect when steps 7–8 are rerun. New
exclusion rules are proposed with their trade-offs on the labeled rows, and applied only after
approval.

## Layout

| Path | Content |
|---|---|
| `config/concepts.py` | concept families, phrases, spelling and word-order variants |
| `config/filters.py` | AI / safety / exclusion term lists, exclusions, overrides |
| `config/anchors.py` | canonical papers, organisations, authors (scanned, not counted) |
| `config/refinements.py` | bare noisy phrases (scanned, not counted) |
| `config/chosen_rules.json` | rule chosen per phrase (written by step 7) |
| `config/dolma_v1_7_source_stats.csv` | Dolma v1.7 per-source documents and OLMo tokens (dataset card) |
| `src/variants.py`, `src/match.py`, `src/stats.py` | variant generation, whole-word matching, Wilson intervals |
| `results/filters/` | features, labels (`dev_labels.csv`, Claude's first pass, review sheets), rule scores, tiers |
| `results/scan/`, `results/scan_summary/` | per-shard scan output (matched documents with context, shard totals); anchor and bare-phrase counts |
| `results/final/` | denominators, results tables (fractions and ppm), README with the rules summary |
| `stage_2/` | Stage 2 rubric, pilot scores per paper and per rater, judge prompt |
| `.env.example` | template for personal settings (Slurm account); copy to `.env` |
| `data/` (gitignored) | Dolma shards, candidates, ids, arXiv / S2 metadata, OLMo tokenizer |

## Tests

`env/bin/python -m pytest -q tests` (offline: matching, filter features, variants, intervals).
