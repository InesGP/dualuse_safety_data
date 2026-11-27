import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import scan_shards as S  # noqa: E402

A = S.build_patterns()


def labels(text):
    return {(g, l): h for (g, l, _), h in S.scan_text(A, text).items()}


def test_whole_word_and_case():
    h = labels("We study Sandbagging by the model and AI scheming, not AI schemingly.")
    assert ("phrase", "model sandbagging") in h            # pattern variant, sentence case
    assert h[("phrase", "model sandbagging")]["n_cs"] == 1
    assert h[("phrase", "AI scheming")]["n"] == 1           # 'schemingly' rejected by word boundary
    assert ("bare", "scheming") in h and h[("bare", "scheming")]["n"] == 1
    h = labels("ai Scheming")                               # matched case-insensitively, not a query form
    assert h[("phrase", "AI scheming")]["n"] == 1 and h[("phrase", "AI scheming")]["n_cs"] == 0


def test_anchors_case_sensitive_and_context():
    h = labels("the anthropic principle; work at Anthropic on Constitutional AI")
    a = h[("anchor", "Anthropic")]
    assert a["n"] == 2 and a["n_cs"] == 1
    assert "«" in h[("anchor", "Constitutional AI")]["ctx"]


def test_shard_roundtrip(tmp_path):
    d = tmp_path / "pes2o"
    d.mkdir()
    recs = [{"id": "1", "text": "Title\n\nReward hacking? No: AI reward hacking.", "created": "x",
             "metadata": {"title": "Title", "year": 2020, "s2fieldsofstudy": ["Computer Science"],
                          "sources": ["ArXiv"]}},
            {"id": "2", "text": "nothing here", "metadata": {"year": 2019}}]
    with gzip.open(d / "pes2o-0000.json.gz", "wt") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    S.scan_shard(A, d / "pes2o-0000.json.gz", tmp_path / "out")
    st = json.loads((tmp_path / "out/pes2o/pes2o-0000.stats.json").read_text())
    assert st["n_docs"] == 2 and st["n_matched_docs"] == 1 and st["cs_docs"] == 1
    row = json.loads((tmp_path / "out/pes2o/pes2o-0000.jsonl").read_text().splitlines()[0])
    assert row["s2_sources"] == ["ArXiv"]
    assert any(h["label"] == "AI reward hacking" for h in row["hits"])
