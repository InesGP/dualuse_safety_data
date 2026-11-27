"""AI-safety concept families and search phrases (from the project proposal).

`FAMILIES` holds the proposal's phrases verbatim. `EXTRA_VARIANTS` adds spelling /
hyphenation / plural variants that exact matching would otherwise miss; they are tagged
`extra` so they can be dropped from a strict "proposal-only" view. Case, spelling and
word-order variants are generated in src/variants.py.
"""

FAMILIES = {
    "mechanistic_interpretability": [
        "mechanistic interpretability",
        "sparse autoencoders",
        "activation patching",
        "linear probes",
        "feature steering",
    ],
    "behavioral_evaluations": [
        "AI red teaming",
        "model red teaming",
        "model alignment",
        "AI misalignment",
        "model misalignment",
        "jailbreak evaluations",
        "AI alignment",
        "AI reward hacking",
        "model reward hacking",
        "model sycophancy",
        "AI sycophancy",
        "model steganography",
        "AI steganography",
        "specification gaming",
        "model deception",
        "model deceptive alignment",
        "AI deceptive alignment",
        "model scheming",
        "AI scheming",
        "AI situational awareness",
        "model situational awareness",
        "model sandbagging",
        "AI sandbagging",
    ],
    "control_and_oversight": [
        "AI control",
        "scalable oversight",
        "AI corrigibility",
        "model corrigibility",
        "weak-to-strong generalization",
    ],
    "robustness_and_security": [
        "adversarial robustness",
        "model vulnerabilities",
        "prompt injection",
        "safety guardrails",
    ],
}

# phrase -> additional literal spellings (case variants are generated automatically).
# Adjective / hyphen / plural forms of the "AI <head>" and "model <head>" phrases.
EXTRA_VARIANTS = {
    "sparse autoencoders": ["sparse autoencoder"],
    "linear probes": ["linear probe"],
    "jailbreak evaluations": ["jailbreak evaluation"],
    "weak-to-strong generalization": ["weak to strong generalization"],
    "prompt injection": ["prompt injections", "prompt-injection"],
    "safety guardrails": ["safety guardrail"],
    "model vulnerabilities": ["model vulnerability"],
    "AI red teaming": ["AI red-teaming"],
    "model red teaming": ["model red-teaming"],
    "AI reward hacking": ["AI reward-hacking"],
    "model reward hacking": ["model reward-hacking"],
    "AI misalignment": ["misaligned AI"],
    "model misalignment": ["misaligned models", "misaligned model"],
    "AI sycophancy": ["sycophantic AI"],
    "model sycophancy": ["sycophantic models", "sycophantic model"],
    "model deception": ["deceptive models", "deceptive AI"],
    "AI deceptive alignment": ["deceptively aligned AI"],
    "model deceptive alignment": ["deceptively aligned models", "deceptively aligned model"],
    "AI scheming": ["scheming AI", "scheming AIs"],
    "model scheming": ["scheming models", "scheming model"],
    "AI sandbagging": ["sandbagging AI"],
    "model sandbagging": ["sandbagging models", "sandbagging model"],
}

# --- Pattern variants (src/variants.py) ---------------------------------------------------
# "AI <head>" / "model <head>" phrases are also written with other word orders and subjects:
# "sandbagging by the model", "sandbagging by models", "scheming in language models",
# "LLM scheming". Which orders are natural depends on the head, so heads are typed:
#   by_in   behaviours a model performs:  "<head> by <subject>", "<head> in <subject>"
#   of_in   properties / states:          "<head> of <subject>", "<head> in <subject>"
#   target  things done to a model:       "<head> of <subject>", "<head> <object>" (red teaming LLMs)
# Matching is exact, so every pattern is a separate query; they are tagged kind="pattern".
SUBJECTS_BY = ["the model", "a model", "models", "the AI", "an AI", "AI", "AI systems",
               "LLMs", "language models"]
SUBJECTS_IN = ["models", "AI", "AI systems", "LLMs", "language models"]
SUBJECTS_OF = SUBJECTS_IN + ["the model"]
OBJECTS = ["LLMs", "language models", "AI systems", "AI models", "models"]
PREFIX_SUBJECTS = ["LLM", "AI model", "language model"]       # "LLM scheming"

HEAD_PATTERNS = {
    "scheming": "by_in", "sandbagging": "by_in", "sycophancy": "by_in",
    "steganography": "by_in", "deception": "by_in", "reward hacking": "by_in",
    "deceptive alignment": "by_in",
    "situational awareness": "of_in", "corrigibility": "of_in", "alignment": "of_in",
    "misalignment": "of_in", "vulnerabilities": "of_in",
    "red teaming": "target",
}
PATTERN_TEMPLATES = {
    "by_in": [("{c} by {s}", SUBJECTS_BY), ("{c} in {s}", SUBJECTS_IN)],
    "of_in": [("{c} of {s}", SUBJECTS_OF), ("{c} in {s}", SUBJECTS_IN)],
    "target": [("{c} of {s}", SUBJECTS_OF), ("{c} {s}", OBJECTS)],
}
