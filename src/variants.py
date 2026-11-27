"""Generate the literal variants of every family phrase (case, spelling, word order)."""
import re

from config.concepts import (EXTRA_VARIANTS, FAMILIES, HEAD_PATTERNS, PATTERN_TEMPLATES,
                             PREFIX_SUBJECTS)

_SMALL = {"a", "an", "and", "of", "the", "to", "for", "in", "on", "or"}


def _is_acronym(word: str) -> bool:
    letters = re.sub(r"[^A-Za-z]", "", word)
    return len(letters) >= 2 and letters.isupper()


def _map_words(text, fn):
    # split on spaces, keep hyphen-joined chunks together and map per sub-word
    out = []
    for i, w in enumerate(text.split(" ")):
        parts = w.split("-")
        out.append("-".join(fn(p, i == 0 and j == 0) for j, p in enumerate(parts)))
    return " ".join(out)


def lower_case(text):
    return _map_words(text, lambda w, first: w if _is_acronym(w) else w.lower())


def sentence_case(text):
    base = lower_case(text)
    return base[:1].upper() + base[1:] if base else base


def title_case(text):
    def f(w, first):
        if _is_acronym(w):
            return w
        if w.lower() in _SMALL and not first:
            return w.lower()
        return w[:1].upper() + w[1:].lower()
    return _map_words(text, f)


def pattern_bases(phrase: str):
    """Word-order / subject variants of an "AI <head>" or "model <head>" phrase (lower-case
    literals, see config/concepts.py). Empty for any other phrase."""
    for prefix in ("AI ", "model "):
        if phrase.startswith(prefix):
            head = phrase[len(prefix):]
            break
    else:
        return []
    kind = HEAD_PATTERNS.get(head)
    if kind is None:
        return []
    out = [f"{m} {head}" for m in PREFIX_SUBJECTS]
    for tpl, subjects in PATTERN_TEMPLATES[kind]:
        out += [tpl.format(c=head, s=s) for s in subjects]
    return out


def variants_for(phrase: str):
    """Return [(text, kind)] with kind in {'core','extra','pattern'}; texts are unique.

    core/extra get lower, Sentence and Title case; pattern variants lower and Sentence case only
    (title-cased "Sandbagging By The Model" is not worth a query).
    """
    seen, out = set(), []
    def add(t, kind):
        if t not in seen:
            seen.add(t)
            out.append((t, kind))
    for base, kind in [(phrase, "core")] + [(e, "extra") for e in EXTRA_VARIANTS.get(phrase, [])]:
        add(base, kind)
        add(lower_case(base), kind)
        add(sentence_case(base), kind)
        add(title_case(base), kind)
    for base in pattern_bases(phrase):
        add(lower_case(base), "pattern")
        add(sentence_case(base), "pattern")
    return out


def literals_for(*phrases):
    """Distinct lower-case literals (core + extra + pattern) of the given phrases, for the
    recall check (which matches case-insensitively)."""
    out = []
    for ph in phrases:
        for t, _ in variants_for(ph):
            t = t.lower()
            if t not in out:
                out.append(t)
    return out


def iter_variants(families=None, phrases=None, forms=(("api", ""),)):
    """Yield dicts {family, phrase, variant, kind, form, query} for the whole concept config.

    `query` = prefix + variant is the literal string sent to the index; `forms` is a list of
    (name, prefix); the local scan uses the default.
    """
    seen = set()            # a query shared by two phrases (e.g. "alignment of models") is run once
    for fam, plist in FAMILIES.items():
        if families and fam not in families:
            continue
        for ph in plist:
            if phrases and ph not in phrases:
                continue
            for text, kind in variants_for(ph):
                if text in seen:
                    continue
                seen.add(text)
                for form, prefix in forms:
                    yield {"family": fam, "phrase": ph, "variant": text, "kind": kind,
                           "form": form, "query": prefix + text}
