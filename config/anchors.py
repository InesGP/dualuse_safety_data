"""Non-phrase signals of AI-safety documents, scanned alongside the concept phrases.

Matching is whole-word; anchors are reported case-SENSITIVELY (n_cs: the form exactly as written
here), since e.g. "anthropic principle" or "corrigibility" in prose are not anchors. Each group is
reported separately; none of these are counted in the concept-family totals.
"""
ANCHORS = {
    "canonical_paper": [
        "Concrete Problems in AI Safety",
        "Risks from Learned Optimization",
        "Superintelligence: Paths, Dangers, Strategies",
        "Deep reinforcement learning from human preferences",
        "AI safety via debate",
        "Scalable agent alignment via reward modeling",
        "Specification gaming: the flip side of AI ingenuity",
        "Goal Misgeneralization in Deep Reinforcement Learning",
        "Zoom In: An Introduction to Circuits",
        "A Mathematical Framework for Transformer Circuits",
        "Toy Models of Superposition",
        "In-context Learning and Induction Heads",
        "Constitutional AI",
        "Unsolved Problems in ML Safety",
        "The Off-Switch Game",
        "Corrigibility",          # MIRI 2015 paper title; also a concept phrase
    ],
    "organisation": [
        "Machine Intelligence Research Institute", "Redwood Research", "Alignment Research Center",
        "Center for AI Safety", "Future of Humanity Institute", "Center for Human-Compatible AI",
        "Centre for the Study of Existential Risk", "Open Philanthropy", "Anthropic",
        "Apollo Research", "Alignment Forum", "LessWrong", "Effective Altruism",
    ],
    "author": [
        "Paul Christiano", "Evan Hubinger", "Eliezer Yudkowsky", "Jan Leike", "Dario Amodei",
        "Chris Olah", "Neel Nanda", "Stuart Armstrong", "Victoria Krakovna", "Rohin Shah",
        "Dylan Hadfield-Menell", "Geoffrey Irving", "Dan Hendrycks", "Jacob Steinhardt",
        "Owain Evans", "Buck Shlegeris", "Ajeya Cotra", "Richard Ngo", "Nick Bostrom",
        "Stuart Russell",
    ],
}
