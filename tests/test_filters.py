import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd  # noqa: E402

import filter_candidates as F  # noqa: E402
import scan_shards as S  # noqa: E402
from src.match import automaton, iter_matches  # noqa: E402

A = F.build()


def feats(text, subset="redpajama-arxiv", meta=None):
    rows = F.doc_features(A, {"id": "x", "subset": subset, "text": text, "meta": meta or {}})
    return {r["phrase"]: r for r in rows}


def test_phrase_does_not_count_as_its_own_ai_term():
    r = feats("We discuss AI alignment at length.")["AI alignment"]
    assert r["n_ai"] == 0                         # the "AI" inside the phrase is ignored
    r = feats("AI alignment matters for large language models.")["AI alignment"]
    assert r["n_ai"] == 1 and r["d_ai"] < 30


def test_window_distance_and_doc_scope():
    far = "Mechanistic interpretability is studied here. " + "x " * 2000 + "We train a neural network."
    r = feats(far)["mechanistic interpretability"]
    assert r["n_ai"] == 1 and r["d_ai"] > 2000
    df = pd.DataFrame([r])
    assert F.RULES["ai:doc"](df).iloc[0] and not F.RULES["ai:w2000"](df).iloc[0]


def test_case_sensitive_acronyms_and_negatives():
    r = feats("Control of avian influenza (AI control) in poultry; ai is lowercase here.")["AI control"]
    assert r["n_ai"] == 0                         # "ai" lower-case is not the acronym; phrase "AI" overlaps
    r = feats("A 13-6 MHz linear probe for ultrasound imaging.")["linear probes"]
    df = pd.DataFrame([r])
    assert r["n_neg"] == 2 and not F.RULES["ai:doc+noneg"](df).iloc[0]


def test_front_matter_and_cs_flag():
    text = "Title on safety\n\nAbstract about AI control problem.\n\n" + "body " * 1000
    r = feats(text, "pes2o", {"title": "Title on safety", "abstract": "Abstract about AI control problem.",
                              "s2fieldsofstudy": ["Computer Science"]})["AI control"]
    assert r["phrase_in_front"] and r["cs"] is True


def test_match_positions_consistent_with_scanner():
    text = "AI scheming and Sandbagging by the model; model sandbagging again."
    hits = S.scan_text(S.build_patterns(), text)
    n_scan = sum(h["n"] for (g, l, _), h in hits.items() if (g, l) == ("phrase", "model sandbagging"))
    B = automaton({"sandbagging by the model": 1, "model sandbagging": 1})
    assert n_scan == len(list(iter_matches(B, text))) == 2
