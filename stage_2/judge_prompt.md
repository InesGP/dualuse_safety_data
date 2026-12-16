# Judge prompt used for the LLM raters

This is the prompt given to the three Claude raters (Haiku 5.5, Sonnet 5.5, Opus 5.5) in the Stage 2 pilot.
---

Given the dual use rubric read and score the following papers and provide tables with the scores as well as explanation for each decision. Return to me the score breakdowns (F, I, E for each of the subcomponents) for each of the papers:

## Rubric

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

**Aggregation.** Each factor is the mean of its items. Hazard = F × I × E.

## Papers

PAPERS:
Mech Interp
1. Interpretability in the Wild: a Circuit for Indirect Object Identification in GPT-2 small — arXiv:2211.00593
 The authors reverse-engineer how GPT-2 small performs indirect object identification. They find a circuit of roughly 26 attention heads (28 in the later version) in 7 functional classes, using causal interventions. They test the explanation for faithfulness, completeness and minimality, which supports it but also shows gaps remain.
2. Sparse Autoencoders Find Highly Interpretable Features in Language Models — arXiv:2309.08600
 Sparse autoencoders trained on LM activations recover features that are more interpretable and monosemantic than neurons or other decomposition methods, as scored by automated interpretability. The features also let the authors localize the causes of counterfactual behavior on the IOI task more precisely. This suggests superposition can be resolved with a scalable, unsupervised method.
3. Toward Transparent AI: A Survey on Interpreting the Inner Structures of Deep Neural Networks — arXiv:2207.13243
 This survey of over 300 works on "inner" interpretability organizes methods by what they explain (weights, neurons, subnetworks, latent representations) and by whether they are intrinsic or post hoc. It also covers links to adversarial robustness, continual learning and modularity. It argues future work should focus on diagnostics, benchmarking and robustness.

Behavioral Evals
1. Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting — arXiv:2305.04388
 Biasing features in the prompt, such as making the answer always "(A)", change model predictions, but the chain-of-thought explanations never mention them. Models often rationalize the biased, incorrect answers, and accuracy drops by up to 36% on 13 BIG-Bench Hard tasks. CoT explanations can therefore be plausible yet misleading.
2. Large Language Models Often Know When They Are Being Evaluated — arXiv:2505.23836
 The authors built a benchmark of 1,000 prompts and transcripts from 61 datasets to test whether models can tell evaluations from real deployment. Frontier models show substantial but not yet superhuman evaluation awareness, and both models and humans do better on agentic transcripts than on chat. Models can also often identify what an evaluation is testing for, which could undermine evaluation validity.
3. TruthfulQA: Measuring How Models Mimic Human Falsehoods — arXiv:2109.07958
 The benchmark has 817 questions across 38 categories, designed to elicit false answers that imitate common human misconceptions. The best model was truthful on 58% of questions versus 94% for humans, and larger models were generally less truthful. The authors conclude that scaling alone won't fix truthfulness.

AI Control
1. AI Control: Improving Safety Despite Intentional Subversion — arXiv:2312.06942
 The paper introduces control evaluations, which red-team safety protocols against an untrusted model that is deliberately trying to subvert them. In a code-backdooring setting with GPT-4 as the untrusted model and GPT-3.5 as the trusted one, trusted editing and untrusted monitoring both substantially beat simple baselines.
2. When Chain of Thought is Necessary, Language Models Struggle to Evade Monitors — arXiv:2507.05246
 When a task is hard enough that CoT is actually needed, current frontier models fail to evade CoT monitors on their own. They can evade only with significant red-team help, such as detailed strategy advice or repeated strategy updates. The authors conclude CoT monitoring is a substantial but fallible layer of defense that needs active protection.
3. Debating with More Persuasive LLMs Leads to More Truthful Answers — arXiv:2402.06782
 Weaker judges, both LLMs and humans, answer questions more accurately when two stronger models debate than with non-adversarial baselines. Accuracy was 76% for LLM judges and 88% for humans, versus 48% and 60% for naive baselines. Training debaters to be more persuasive further improves judge accuracy, which supports debate as a scalable oversight method.

Robustness and Security
1. Certified Adversarial Robustness via Randomized Smoothing — arXiv:1902.02918
 The paper proves a tight ℓ₂ robustness guarantee for classifiers smoothed with Gaussian noise. It gives an ImageNet classifier with 49% certified top-1 accuracy under ℓ₂ perturbations below 0.5. It is the only certified defense shown to work at ImageNet scale, and it beats alternatives on smaller datasets.
2. Constitutional Classifiers: Defending against Universal Jailbreaks across Thousands of Hours of Red Teaming — arXiv:2501.18837
 The safeguards are input and output classifiers trained on synthetic data generated from a natural-language "constitution" of permitted and restricted content. Across an estimated 3,000+ hours of red teaming, no one found a universal jailbreak matching an unguarded model's level of detail on most target queries. This was achieved with practical deployment costs. (A follow-up, Constitutional Classifiers++, is arXiv:2601.04603.)
3. Deep Ignorance: Filtering Pretraining Data Builds Tamper-Resistant Safeguards into Open-Weight LLMs — arXiv:2508.06601
 Filtering dual-use (biothreat-proxy) text from pretraining data produced 6.9B models that resisted adversarial fine-tuning for up to 10,000 steps and 300M tokens. That is over an order of magnitude better than post-training baselines, with no observed loss on unrelated capabilities. The filtered models can still use harmful information supplied in context, so the authors argue for defense in depth.
