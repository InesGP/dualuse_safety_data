"""Phrase variant generation (src/variants.py): case, spelling and word-order variants."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.variants import iter_variants, variants_for  # noqa: E402


def test_variants():
    t = [v for v, k in variants_for("AI alignment") if k != "pattern"]
    assert t == ["AI alignment", "AI Alignment"]
    t = [v for v, _ in variants_for("weak-to-strong generalization")]
    assert "Weak-to-strong generalization" in t and "Weak-to-Strong Generalization" in t
    assert "weak to strong generalization" in t
    t = [v for v, k in variants_for("mechanistic interpretability")]
    assert t[:3] == ["mechanistic interpretability", "Mechanistic interpretability",
                     "Mechanistic Interpretability"]


def test_pattern_variants():
    t = {v for v, _ in variants_for("model sandbagging")}
    for q in ["sandbagging by the model", "sandbagging by models", "Sandbagging by models",
              "sandbagging in language models", "LLM sandbagging", "sandbagging models"]:
        assert q in t, q
    assert "sandbagging by the Model" not in t and "Sandbagging By The Model" not in t   # no title-case patterns
    # head not typed in HEAD_PATTERNS -> no patterns; non AI/model prefix -> none
    assert {k for _, k in variants_for("AI control")} == {"core"}
    assert {k for _, k in variants_for("scalable oversight")} == {"core"}
    # the same query is generated once even when two phrases produce it
    qs = [r["query"] for r in iter_variants()]
    assert len(qs) == len(set(qs))
