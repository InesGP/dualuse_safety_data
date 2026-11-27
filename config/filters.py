"""Context-term lists for filtering scan matches into tiers (scripts/filter_candidates.py).

tier 1 = document matches a family phrase (the scan);
tier 2 = it is about AI/ML (an AI_TERMS hit in the rule's scope);
tier 3 = it is about AI safety (an AI_TERMS hit AND a SAFETY_TERMS hit, generic or family-specific).

Matching is whole-word and case-insensitive, except CASE_SENSITIVE terms (short acronyms such as
"AI" that collide with ordinary words or other languages when lower-cased).
"""
AI_TERMS = [
    "AI", "A.I.", "artificial intelligence", "AI system", "AI systems", "AI model", "AI models",
    "machine learning", "deep learning", "reinforcement learning", "neural network",
    "neural networks", "neural net", "deep neural network", "deep neural networks",
    "language model", "language models", "large language model", "large language models",
    "LLM", "LLMs", "foundation model", "foundation models", "GPT", "GPT-2", "GPT-3", "GPT-4",
    "ChatGPT", "BERT", "transformer-based", "transformer model", "transformer models",
    "attention heads", "pretrained model", "pre-trained model", "fine-tuning", "RLHF",
    # vision / speech / NLP / classic ML vocabulary (ML papers that never say "deep learning")
    "CNN", "CNNs", "convolutional", "recurrent neural", "LSTM", "GAN", "GANs", "autoencoder",
    "autoencoders", "classifier", "classifiers", "supervised learning", "unsupervised learning",
    "self-supervised", "training data", "training set", "computer vision", "NLP",
    "natural language processing", "speech recognition", "machine translation", "embeddings",
    "gradient descent", "backpropagation", "agent", "agents", "policy gradient",
    # interpretability vocabulary that implies a neural network
    "polysemantic", "monosemantic", "residual stream", "attention head", "MLP", "MLPs",
    "language modeling", "toy model", "toy models",
]

SAFETY_TERMS = {
    "generic": [
        "AI safety", "AI alignment", "alignment problem", "value alignment", "misaligned",
        "misalignment", "aligned AI", "existential risk", "catastrophic risk", "x-risk",
        "AGI", "superintelligence", "superintelligent", "human values", "RLHF",
        "reward hacking", "specification gaming", "deceptive", "deception", "oversight",
        "corrigibility", "corrigible", "safe AI", "trustworthy AI", "harmful", "misuse",
        "jailbreak", "jailbreaking", "red teaming", "red-teaming", "dangerous capabilities",
        "AI risk", "AI risks", "risks from AI", "AI governance", "controllability",
        "uncontrollable", "human control", "safety-critical",
        # governance counts as AI safety (user review, 2026-11-25); bare "safety" removed
        # (it matched food / lab / patient safety)
        "AI regulation", "regulation of AI", "regulating AI", "AI policy", "AI policies",
        "governance of AI", "AI Act", "AI strategy", "AI strategies", "AI accountability",
    ],
    "mechanistic_interpretability": [
        "interpretability", "mechanistic interpretability", "circuits", "superposition",
        "induction heads", "polysemantic", "monosemantic", "features in", "neuron activations",
        "residual stream", "probing classifier", "explainability",
    ],
    "behavioral_evaluations": [
        "evaluation", "benchmark", "red team", "sycophancy", "deceptive alignment", "scheming",
        "situational awareness", "sandbagging", "model organisms",
    ],
    "control_and_oversight": [
        "control problem", "scalable oversight", "monitoring", "shutdown", "off-switch",
        "human oversight", "weak-to-strong",
    ],
    "robustness_and_security": [
        "adversarial attack", "adversarial attacks", "adversarial examples", "jailbreak",
        "prompt injection", "backdoor", "data poisoning", "attacker", "security",
    ],
}

CASE_SENSITIVE = {"AI", "A.I.", "AGI", "GPT", "GPT-2", "GPT-3", "GPT-4", "BERT", "LLM", "LLMs",
                  "RLHF", "CNN", "CNNs", "LSTM", "GAN", "GANs", "NLP", "MLP", "MLPs", "HCI", "CHI",
                  "AI Act", "HPAI", "LPAI", "PV", "PID", "HVAC", "CVE", "TLS", "DDoS"}

# Exclusion / context term groups (user review, 2026-11-25). Each group is counted anywhere in the
# document (n_x_<group>) and flagged in the front matter (front_x_<group>, title + abstract);
# how each group is used is decided in scripts/filter_candidates.py excluded().
XGROUPS = {
    # not about AI: dropped from tier 2 when in the front matter, or anywhere in a document
    # with few AI terms (a single passing "steering wheel" no longer drops an AI-ethics paper);
    # "radar" drops only papers with few AI terms, wherever it occurs
    "notai": ["steering wheel", "steering wheels", "ultrasound probe", "ultrasound probes",
              "molecular ultrasound", "molecular probe", "molecular probes"],
    "radar": ["radar", "radars", "jammer", "jammers", "jamming"],
    # AI, not AI safety: dropped from tier 3 when in the front matter
    "av": ["autonomous vehicle", "autonomous vehicles"],
    "imgalign": ["text-to-image", "image alignment", "image-text alignment", "text-image alignment",
                 "image registration", "image-to-model alignment", "vision-language alignment"],
    # human-computer interaction (behavioral_evaluations: dropped from tier 3 unless strongly
    # connected to AI safety, see "strong")
    "hci": ["human-computer interaction", "HCI", "human-AI interaction", "human-robot interaction",
            "human-machine teaming", "human-AI teaming", "human-agent teaming", "human-AI team",
            "human-AI collaboration", "user study", "user studies", "usability", "user experience",
            "CHI", "mental model", "mental models", "co-writing"],
    # cyber / game-theory deception (approved 2026-11-25 for "model deception", option A)
    "cyberdec": ["honeypot", "honeypots", "honeynet", "honeynets", "signaling game",
                 "signaling games", "hypergame", "hypergames", "cyber deception", "cyber-deception",
                 "cyberdeception", "jamming", "jammer", "jammers", "jammed", "defender"],
    # "AI" = avian influenza / artificial insemination / E. coli BL21-AI (approved 2026-11-26:
    # >= 2 mentions anywhere -> dropped from tier 2), and industrial / building control
    # vocabulary (approved for "AI control", see PHRASE_TIER3_DROP)
    "aiacronym": ["avian influenza", "influenza", "artificial insemination", "insemination",
                  "HPAI", "LPAI", "H5N1", "H7N9", "poultry", "BL21-AI", "BL21"],
    "industrial": ["HVAC", "air conditioning", "air conditioner", "air conditioners", "chiller",
                   "chillers", "building energy", "energy management", "smart grid", "microgrid",
                   "photovoltaic", "PV", "inverter", "inverters", "torque", "PID", "fuzzy control",
                   "fuzzy logic", "process control", "industrial control", "drying", "irrigation",
                   "greenhouse", "boiler", "motor control", "power plant", "manufacturing"],
    # robustness_and_security scope (2026-11-27): adversarial-ML vocabulary (used by the
    # "advml:doc" tier-3 rule of "adversarial robustness"), and pure cyber-security vocabulary
    # (counted only; a pure-cyber exclusion was evaluated and not adopted)
    "advml": ["adversarial training", "adversarially trained", "adversarially robust",
              "adversarial robustness", "adversarial example", "adversarial examples",
              "adversarial attack", "adversarial attacks", "adversarial perturbation",
              "adversarial perturbations", "adversarial input", "adversarial inputs",
              "adversarial machine learning", "adversarial defense", "adversarial defence",
              "evasion attack", "evasion attacks", "poisoning attack", "poisoning attacks",
              "data poisoning", "backdoor attack", "backdoor attacks", "trojan attack",
              "membership inference", "model inversion", "model extraction", "model stealing",
              "gradient leakage", "certified robustness", "robustness certification"],
    "cyber": ["malware", "intrusion detection", "network security", "firewall", "phishing",
              "ransomware", "botnet", "DDoS", "denial of service", "SQL injection",
              "buffer overflow", "cross-site scripting", "penetration testing", "CVE", "zero-day",
              "exploit", "exploits", "cyberattack", "cyberattacks", "cyber attack", "cyber attacks",
              "cybersecurity", "cyber security", "TLS", "encryption", "cryptographic",
              "authentication", "access control"],
    "strong": ["AI safety", "AI alignment", "alignment problem", "misaligned AI", "existential risk",
               "existential safety", "catastrophic risk", "x-risk", "AGI", "superintelligence",
               "superintelligent", "deceptive alignment", "reward hacking", "specification gaming",
               "scalable oversight", "corrigibility", "power-seeking", "treacherous turn",
               "inner alignment", "outer alignment", "AI governance", "AI risk", "AI risks",
               "dangerous capabilities", "red teaming", "red-teaming", "value alignment"],
}
# peS2o fields of study / arXiv primary categories excluded from tier 2 (user review)
EXCLUDE_FIELDS = ["Physics", "Materials Science"]          # only when not also Computer Science
EXCLUDE_ARXIV_PREFIXES = ["astro-ph", "hep-", "cond-mat.mtrl-sci"]
# per-phrase tier-3 drops: phrase -> [(XGROUPS group, min count anywhere in the document,
#   keep if the paper has at least this many strong AI-safety terms, or None)]
PHRASE_TIER3_DROP = {
    "model deception": [("cyberdec", 10, None)],      # approved 2026-11-25 (option A)
    "AI control": [("industrial", 2, 3)],             # approved 2026-11-26 (option B)
}
# per-phrase rule overrides chosen by the user, replacing score_filters.py's automatic choice
RULE_OVERRIDES = {
    "scalable oversight": {"tier2": "all"},                  # approved 2026-11-26
    "model deception": {"tier2": "ai:doc"},                  # approved 2026-11-26
    # adversarial ML counts as AI safety (scope widened 2026-11-27): tier 3 needs >= 1
    # adversarial-ML term; tier 2 also accepts abstract-only records with an AI term
    "adversarial robustness": {"tier2": "ai:doc5+cs|abstract", "tier3": "advml:doc"},
}
AIACRONYM_MIN = 2                                           # approved 2026-11-26
# per-phrase requirement on top of the chosen tier-2 rule
PHRASE_REQUIRE = {"model alignment": "ai:w500"}

# per-phrase exclusions tested as an optional add-on to each rule
NEGATIVE_TERMS = {
    "linear probes": ["ultrasound", "ultrasonography", "transducer", "MHz", "sonographic",
                      "hash table", "hashing", "Doppler"],
    "feature steering": ["steering wheel", "vehicle", "paddle shifters", "dashboard"],
    "safety guardrails": ["highway", "roadside", "guardrail system", "steel"],
    "model alignment": ["CAD", "protein", "mesh", "point cloud", "registration", "molecular",
                        "sequence alignment"],
    "AI control": ["game", "player", "players", "NPC"],
    "activation patching": ["Solaris", "patch utilities", "kernel patch"],
    "model vulnerabilities": ["vulnerability to", "social vulnerability", "flood"],
    "sparse autoencoders": ["fault diagnosis", "hyperspectral", "EEG", "remote sensing"],
}



def load_chosen_rules():
    """Per-phrase rules picked by scripts/score_filters.py (config/chosen_rules.json)."""
    import json
    from pathlib import Path
    p = Path(__file__).with_name("chosen_rules.json")
    return json.loads(p.read_text()) if p.exists() else {}
