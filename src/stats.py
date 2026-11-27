"""Small shared helpers: Wilson score intervals and file-name slugs."""
import math
import re


def slug(phrase: str) -> str:
    """'AI red teaming' -> 'ai_red_teaming' (file names)."""
    return re.sub(r"[^a-z0-9]+", "_", phrase.lower()).strip("_")


def wilson(k: int, n: int, z: float = 1.96):
    """(proportion, lower, upper) Wilson score interval for k successes in n trials."""
    if n == 0:
        return (None, None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0.0, c - h), min(1.0, c + h))
