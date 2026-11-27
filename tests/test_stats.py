import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.stats import slug, wilson  # noqa: E402


def test_wilson():
    p, lo, hi = wilson(5, 10)
    assert p == 0.5 and lo < 0.5 < hi
    assert wilson(0, 0) == (None, None, None)
    assert wilson(10, 10)[2] == 1.0


def test_slug():
    assert slug("AI red teaming") == "ai_red_teaming"
    assert slug("weak-to-strong generalization") == "weak_to_strong_generalization"
