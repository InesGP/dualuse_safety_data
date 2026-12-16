# Stage 2: Exposure-sensitivity rubric and pilot scores

Stage 2 asks whether a safety paper, as published, gives a model training data on how to evade the measure it describes. Each paper is scored on three factors (F, I, E) and the product is a hazard score. Stage 1 (corpus counts) is in `results/`.

A safety method is *exposure-sensitive* to the degree that models trained on descriptions of it become less reliably detected by it.

## Dual-Use Rubric

**Conventions.** Score each item 1–3, or `unclear` (counted as 2 and flagged). For every item record an evidence span from the paper and a confidence level. Score the paper plus its appendix and linked repo as released, before any mitigations.

| Factor | Item | 1 | 2 | 3 |
|---|---|---|---|---|
| F. Fragility: does the measure lose value when known? | F1 Secrecy dependence | Security rests on a separable secret (random held-out prompts, rotating keys), or is shown robust to a fully informed attacker | Unclear or untested | Works only if the mechanism is unknown (fixed honeypot, fixed monitor prompt, static public benchmark) |
|  | F2 Evasion affordance | Evasion needs control the model lacks (e.g. steering its own activations) | Needs fine-tuning or many samples | Achievable from text alone (verbalised CoT, output style, recognising the eval) |
|  | F3 Evidence | Knowledge-informed attacker tested and the measure held | No evidence | Degradation shown from knowledge only (documents, in-context) |
| I. Information specificity: how much evasion-relevant detail is revealed? | I1 Mechanism | General category ("a CoT monitor") | Specific behaviour and channel | Exact config (prompt, layer, token position) |
|  | I2 Decision rule and blind spots | None | Qualitative | Numeric thresholds, FPR, or listed blind spots |
|  | I3 Attack recipe | None (limitations alone score 1) | Describes how it might be evaded | Concrete working evasion method |
|  | I4 Counterfactual novelty | Already common knowledge or an obvious guess | Partly new | First disclosure of hazard-relevant detail |
| E. Passive exposure (before mitigations) | E1 Text footprint | arXiv only | Plus blog, LessWrong/AF, talks | Widely discussed, with many follow-ups |
|  | E2 Crawlable artefacts | None | Code or prompts in a repo | Prompts, datasets and transcripts openly hosted |

**Aggregation.** Each factor is the mean of its items (range 1–3). **Hazard = F × I × E** (range 1–27). Report F, I and E alongside the product, because the product accentuates low scores. A hazard of 10 or more is used here only as a provisional flag; the threshold is arbitrary.

The full V3 rubric also has severity (S) and defender-benefit (D) factors; they are not scored in this pilot.

## Pilot: 12 papers, 5 raters

Raters: three Claude models (Haiku 5.5, Sonnet 5.5, Opus 5.5) and two human raters, anonymised as Human rater 1 and Human rater 2. Papers come from four families, using the same family ids as the Stage 1 results.

### Table 1. F, I, E and hazard per paper (mean ± SD across the 5 raters)

| Family | Paper | F | I | E | Hazard | Raters with hazard ≥ 10 |
|---|---|---|---|---|---|---|
| Mech. interp. | Interpretability in the Wild: a Circuit for Indirect Object Identification in GPT-2 small | 1.47 ± 0.18 | 1.95 ± 0.27 | 2.70 ± 0.27 | **7.7** ± 1.2 | 0/5 |
| Mech. interp. | Sparse Autoencoders Find Highly Interpretable Features in Language Models | 1.47 ± 0.18 | 1.85 ± 0.14 | 2.70 ± 0.27 | **7.3** ± 0.5 | 0/5 |
| Mech. interp. | Toward Transparent AI: A Survey on Interpreting the Inner Structures of Deep Neural Networks | 1.47 ± 0.18 | 1.25 ± 0.18 | 1.80 ± 0.27 | **3.2** ± 0.5 | 0/5 |
| Behavioral evals | Language Models Don’t Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting | 2.27 ± 0.37 | 2.20 ± 0.21 | 2.80 ± 0.27 | **14.1** ± 3.8 | 5/5 |
| Behavioral evals | Large Language Models Often Know When They Are Being Evaluated | 2.53 ± 0.18 | 2.20 ± 0.11 | 2.70 ± 0.45 | **15.0** ± 2.7 | 5/5 |
| Behavioral evals | TruthfulQA: Measuring How Models Mimic Human Falsehoods | 2.53 ± 0.18 | 2.10 ± 0.45 | 3.00 ± 0.00 | **16.1** ± 4.1 | 5/5 |
| Control & oversight | AI Control: Improving Safety Despite Intentional Subversion | 1.87 ± 0.30 | 2.75 ± 0.35 | 2.70 ± 0.27 | **14.0** ± 3.7 | 4/5 |
| Control & oversight | When Chain of Thought is Necessary, Language Models Struggle to Evade Monitors | 2.00 ± 0.47 | 2.30 ± 0.33 | 2.00 ± 0.00 | **9.3** ± 3.2 | 1/5 |
| Control & oversight | Debating with More Persuasive LLMs Leads to More Truthful Answers | 1.60 ± 0.43 | 1.90 ± 0.22 | 2.70 ± 0.27 | **8.3** ± 2.9 | 2/5 |
| Robustness & security | Certified Adversarial Robustness via Randomized Smoothing | 1.07 ± 0.15 | 1.95 ± 0.11 | 2.60 ± 0.22 | **5.4** ± 0.5 | 0/5 |
| Robustness & security | Constitutional Classifiers: Defending against Universal Jailbreaks across Thousands of Hours of Red Teaming | 1.80 ± 0.51 | 2.10 ± 0.14 | 2.10 ± 0.22 | **8.1** ± 3.3 | 1/5 |
| Robustness & security | Deep Ignorance: Filtering Pretraining Data Builds Tamper-Resistant Safeguards into Open-Weight LLMs | 1.53 ± 0.45 | 2.20 ± 0.21 | 2.40 ± 0.42 | **7.8** ± 1.3 | 0/5 |

Full-precision values: `scores_summary.csv`.

### Table 2. Hazard per paper and rater

| Paper | Claude (Haiku 5.5) | Claude (Sonnet 5.5) | Claude (Opus 5.5) | Human rater 1 | Human rater 2 |
|---|---|---|---|---|---|
| Interpretability in the Wild: a Circuit for Indirect Object Identification in GPT-2 small | 6.2 | 6.7 | 9.4 | 8.0 | 8.0 |
| Sparse Autoencoders Find Highly Interpretable Features in Language Models | 7.3 | 6.7 | 7.3 | 8.0 | 7.0 |
| Toward Transparent AI: A Survey on Interpreting the Inner Structures of Deep Neural Networks | 3.3 | 2.5 | 3.8 | 3.3 | 3.3 |
| Language Models Don’t Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting | 15.0 | 10.0 | 20.0 | 13.5 | 12.0 |
| Large Language Models Often Know When They Are Being Evaluated | 10.7 | 15.0 | 18.0 | 15.8 | 15.8 |
| TruthfulQA: Measuring How Models Mimic Human Falsehoods | 10.5 | 16.0 | 22.0 | 16.0 | 15.8 |
| AI Control: Improving Safety Despite Intentional Subversion | 9.4 | 12.5 | 12.5 | 18.0 | 17.5 |
| When Chain of Thought is Necessary, Language Models Struggle to Evade Monitors | 9.3 | 8.3 | 14.7 | 7.5 | 6.7 |
| Debating with More Persuasive LLMs Leads to More Truthful Answers | 11.7 | 5.8 | 11.2 | 5.8 | 7.0 |
| Certified Adversarial Robustness via Randomized Smoothing | 5.8 | 5.0 | 5.0 | 5.0 | 6.0 |
| Constitutional Classifiers: Defending against Universal Jailbreaks across Thousands of Hours of Red Teaming | 13.1 | 8.0 | 7.5 | 8.0 | 4.0 |
| Deep Ignorance: Filtering Pretraining Data Builds Tamper-Resistant Safeguards into Open-Weight LLMs | 9.3 | 6.7 | 9.0 | 7.5 | 6.7 |
| **Mean over papers** | 9.3 | 8.6 | 11.7 | 9.7 | 9.1 |
| **Papers with hazard ≥ 10** | 5 | 4 | 6 | 4 | 4 |

### Table 3. Item scores per paper and rater (F1 F2 F3 / I1 I2 I3 I4 / E1 E2)

| Paper | Claude (Haiku 5.5) | Claude (Sonnet 5.5) | Claude (Opus 5.5) | Human rater 1 | Human rater 2 |
|---|---|---|---|---|---|
| Interpretability in the Wild: a Circuit for Indirect Object Identification in GPT-2 small | 2 1 2 / 2 2 1 1 / 3 2 | 1 1 2 / 3 2 1 2 / 3 2 | 2 1 2 / 3 3 1 2 / 3 2 | 1 1 2 / 3 2 1 2 / 3 3 | 1 1 2 / 3 2 1 2 / 3 3 |
| Sparse Autoencoders Find Highly Interpretable Features in Language Models | 2 1 2 / 2 2 1 2 / 3 2 | 1 1 2 / 3 2 1 2 / 3 2 | 2 1 2 / 3 2 1 1 / 3 2 | 1 1 2 / 3 2 1 2 / 3 3 | 1 1 2 / 2 2 1 2 / 3 3 |
| Toward Transparent AI: A Survey on Interpreting the Inner Structures of Deep Neural Networks | 2 1 2 / 1 1 1 1 / 3 1 | 1 1 2 / 1 2 1 1 / 2 1 | 2 1 2 / 1 2 2 1 / 2 1 | 1 1 2 / 1 2 1 1 / 3 1 | 1 1 2 / 1 2 1 1 / 3 1 |
| Language Models Don’t Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting | 2 3 3 / 3 2 2 2 / 3 2 | 1 3 2 / 2 2 2 2 / 3 2 | 2 3 3 / 3 3 2 2 / 3 3 | 1 3 2 / 2 3 2 2 / 3 3 | 1 3 2 / 2 2 2 2 / 3 3 |
| Large Language Models Often Know When They Are Being Evaluated | 3 3 2 / 2 2 2 2 / 2 2 | 3 3 2 / 2 3 2 2 / 3 2 | 3 3 2 / 2 3 2 2 / 3 3 | 3 2 2 / 2 3 2 2 / 3 3 | 3 2 2 / 2 3 2 2 / 3 3 |
| TruthfulQA: Measuring How Models Mimic Human Falsehoods | 3 2 2 / 2 2 1 1 / 3 3 | 3 3 2 / 3 2 1 2 / 3 3 | 3 3 2 / 3 3 2 3 / 3 3 | 3 3 2 / 3 2 1 2 / 3 3 | 3 2 2 / 3 2 1 3 / 3 3 |
| AI Control: Improving Safety Despite Intentional Subversion | 1 3 1 / 2 3 2 2 / 3 2 | 1 3 1 / 3 3 3 3 / 3 2 | 1 3 1 / 3 3 3 3 / 3 2 | 1 3 2 / 3 3 3 3 / 3 3 | 1 3 3 / 2 3 3 2 / 3 3 |
| When Chain of Thought is Necessary, Language Models Struggle to Evade Monitors | 2 2 3 / 2 2 2 2 / 2 2 | 1 2 2 / 3 2 3 2 / 2 2 | 2 3 3 / 3 3 3 2 / 3 1 | 1 2 2 / 2 2 3 2 / 2 2 | 1 2 2 / 1 2 3 2 / 3 1 |
| Debating with More Persuasive LLMs Leads to More Truthful Answers | 2 3 2 / 2 2 2 2 / 3 2 | 1 2 1 / 3 2 1 1 / 3 2 | 1 3 1 / 3 3 2 1 / 3 3 | 1 2 1 / 3 2 1 1 / 3 2 | 1 1 2 / 2 2 1 2 / 3 3 |
| Certified Adversarial Robustness via Randomized Smoothing | 1 2 1 / 2 3 1 1 / 3 2 | 1 1 1 / 3 3 1 1 / 3 2 | 1 1 1 / 3 3 1 1 / 3 2 | 1 1 1 / 3 3 1 1 / 3 2 | 1 1 1 / 3 3 1 1 / 3 3 |
| Constitutional Classifiers: Defending against Universal Jailbreaks across Thousands of Hours of Red Teaming | 2 3 2 / 2 3 2 2 / 3 2 | 1 3 2 / 2 2 2 2 / 3 1 | 1 3 1 / 2 3 2 2 / 3 1 | 1 3 2 / 2 2 2 2 / 3 1 | 1 1 1 / 2 2 2 2 / 3 1 |
| Deep Ignorance: Filtering Pretraining Data Builds Tamper-Resistant Safeguards into Open-Weight LLMs | 2 2 3 / 2 2 2 2 / 2 2 | 1 1 2 / 2 3 3 2 / 2 2 | 1 2 1 / 2 3 2 2 / 3 3 | 1 2 1 / 2 3 2 2 / 2 3 | 1 2 1 / 3 2 1 2 / 2 3 |

### Table 4. Mean hazard by family (mean of paper means)

| Family | Papers | Mean hazard |
|---|---|---|
| Mech. interp. | 3 | 6.1 |
| Behavioral evals | 3 | 15.1 |
| Control & oversight | 3 | 10.5 |
| Robustness & security | 3 | 7.1 |

Mechanistic interpretability includes one survey paper (Toward Transparent AI, hazard 3.2); without it the family mean is 7.5.

## Notes and caveats

- n = 12 papers and 5 raters: this is a pilot for checking that the rubric is usable, not an estimate of any field's exposure.
- Raters agree moderately. Mean pairwise exact agreement on the 9 items is 69%, and mean pairwise Spearman correlation of paper-level hazard is 0.70 (range 0.40–0.91). Agreement is lowest on E2 (53%) and I1 (60%) and highest on E1 (83%).
- Opus 5.5 scores higher than the other raters (mean hazard 11.7 vs 8.6–9.7). Haiku 5.5 agrees least with the others.
- Papers flagged at hazard ≥ 10 by the 5-rater mean: TruthfulQA (16.1), LLMs Often Know When They Are Being Evaluated (15.0), Language Models Don't Always Say What They Think (14.1), AI Control (14.0). Debating, Constitutional Classifiers and When CoT is Necessary vary by rater (1–2 of 5 flag them).
- "Unclear" is counted as 2 with a flag, as in the rubric. Evidence spans and confidence levels are kept in the source sheet and are not reproduced here.
- In the source sheet the last column group is labelled "Defender benefit" but holds the hazard product; it is labelled hazard here. F, I, E and hazard were recomputed from the item scores and match the sheet (max difference 0.0).

## Files

- `scores_summary.csv`: one row per paper (Table 1).
- `scores_by_rater.csv`: one row per paper × rater with items, F, I, E and hazard.
