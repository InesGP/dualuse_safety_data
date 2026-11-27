"""Whole-word, case-insensitive multi-pattern matching (Aho-Corasick) shared by the scanner and
the filters. Word boundary = ASCII alphanumeric; offsets refer to the
original text (lower-casing keeps lengths aligned)."""
import ahocorasick


def lower_same_len(text):
    low = text.lower()
    if len(low) == len(text):
        return low
    return "".join(c.lower()[0] if len(c.lower()) else c for c in text)


def _alnum(c):
    return c.isascii() and c.isalnum()


def automaton(patterns):
    """patterns: {literal: payload}; literals are matched case-insensitively."""
    A = ahocorasick.Automaton()
    for lit, payload in patterns.items():
        A.add_word(lit.lower(), (lit.lower(), payload))
    A.make_automaton()
    return A


def iter_matches(A, text, low=None):
    """Yield (start, end_exclusive, surface, payload) for every whole-word match."""
    low = lower_same_len(text) if low is None else low
    n = len(text)
    for end, (lit, payload) in A.iter(low):
        start = end - len(lit) + 1
        if (start > 0 and _alnum(text[start - 1])) or (end + 1 < n and _alnum(text[end + 1])):
            continue
        yield start, end + 1, text[start:end + 1], payload
