#!/usr/bin/env python
"""Score every filter rule against the hand-labeled dev set and pick one rule per phrase.

Labels (results/filters/dev_labels.csv): 0 = not AI, 1 = AI/ML not safety, 2 = AI safety.
Tier 2 target = label >= 1; tier 3 target = label == 2. For each phrase and each rule:
precision and recall with Wilson 95% CIs. Choice per phrase and tier: the first rule (in the
simplicity order of RULES) whose recall >= --min-recall, with the highest precision; phrases
with fewer than --min-labeled labeled docs (or no positives) fall back to the rule that is best
on all labeled docs pooled. A phrase-specific choice needs >= --min-pos positives; a phrase with
>= --min-labeled labeled docs and NO positives for a tier gets rule "none" (headline count 0);
the documents the default rule would keep are written to an audit list for labeling. Writes results/filters/rule_scores.csv and config/chosen_rules.json.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd  # noqa: E402

from filter_candidates import OUT, OVERRIDE_ONLY, RULES, excluded, load_features  # noqa: E402
from config.filters import RULE_OVERRIDES  # noqa: E402
from src.stats import wilson  # noqa: E402


def dev_frame():
    lab = pd.read_csv(OUT / "dev_labels.csv", dtype={"doc_id": str})
    lab = lab[lab.label.astype(str).str.strip().isin(["0", "1", "2"])].copy()
    lab["label"] = lab.label.astype(int)
    f = load_features()
    f["key"] = f.arxiv_id.where(f.subset != "pes2o", f.doc_id).astype(str)
    m = lab.merge(f, left_on=["phrase", "doc_id"], right_on=["phrase", "key"], how="left",
                  suffixes=("", "_f"))
    missing = m.n_phrase.isna().sum()
    if missing:
        print(f"WARNING: {missing} labeled rows have no feature row (dropped)")
    return m[m.n_phrase.notna()].reset_index(drop=True)


def metrics(keep, truth):
    tp = int((keep & truth).sum())
    p, plo, phi = wilson(tp, int(keep.sum()))
    r, rlo, rhi = wilson(tp, int(truth.sum()))
    return {"kept": int(keep.sum()), "tp": tp, "pos": int(truth.sum()), "precision": p,
            "precision_lo": plo, "recall": r, "recall_lo": rlo}


def choose(scores, tier, min_recall):
    """highest-precision rule with recall >= min_recall; with min_recall < 1 a rule missing at
    most ONE positive also qualifies (with 4 positives, 0.85 would otherwise force "all")."""
    s = scores[(scores.tier == tier) & ~scores.rule.isin(OVERRIDE_ONLY)]
    ok = s.recall >= min_recall
    if min_recall < 1:
        ok |= (s.pos - s.tp <= 1) & (s.tp >= 1)
    s = s[ok]
    if s.empty:
        return None
    s = s.assign(order=s.rule.map({r: i for i, r in enumerate(RULES)}))
    # exact dev ties (same precision AND same recall) -> the rule keeping fewer corpus papers
    # (approved 2026-11-26)
    return s.sort_values(["precision", "tp", "corpus_kept", "order"],
                         ascending=[False, False, True, True]).iloc[0].rule


def corpus_counts():
    """unique papers each rule keeps per (phrase, tier) in the whole corpus, after exclusions."""
    f = load_features()
    out = []
    for ph, g in f.groupby("phrase"):
        for name, fn in RULES.items():
            base = fn(g)
            for tier in ("tier2", "tier3"):
                out.append({"phrase": ph, "rule": name, "tier": tier,
                            "corpus_kept": g[base & ~excluded(g, tier)].doc_key.nunique()})
    c = pd.DataFrame(out)
    allc = c.groupby(["rule", "tier"]).corpus_kept.sum().reset_index().assign(phrase="ALL")
    return pd.concat([c, allc])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min-recall", type=float, default=0.85)
    ap.add_argument("--min-labeled", type=int, default=10)
    ap.add_argument("--min-pos", type=int, default=3)
    args = ap.parse_args()
    dev = dev_frame()
    tiers = {"tier2": dev.label >= 1, "tier3": dev.label == 2}
    rows = []
    for name, fn in RULES.items():
        base = fn(dev)
        for tier, truth in tiers.items():
            keep = base & ~excluded(dev, tier)
            if name in OVERRIDE_ONLY:
                if OVERRIDE_ONLY[name] != tier:
                    continue
            elif tier == "tier3" and "&safety" not in name and name not in ("all", "none"):
                continue
            elif tier == "tier2" and "&safety" in name:
                continue
            rows.append({"phrase": "ALL", "rule": name, "tier": tier, **metrics(keep, truth)})
            for ph, idx in dev.groupby("phrase").groups.items():
                rows.append({"phrase": ph, "rule": name, "tier": tier,
                             **metrics(keep.loc[idx], truth.loc[idx])})
    scores = pd.DataFrame(rows).merge(corpus_counts(), on=["phrase", "rule", "tier"], how="left")
    scores.to_csv(OUT / "rule_scores.csv", index=False)

    pooled = scores[scores.phrase == "ALL"]
    default = {t: choose(pooled, t, args.min_recall) or "all" for t in tiers}
    chosen = {"_default": default, "_min_recall": args.min_recall}
    n_lab = dev.groupby("phrase").size()
    for ph, n in n_lab.items():
        s = scores[scores.phrase == ph]
        c = {}
        for t in tiers:
            pos = s[s.tier == t].pos.max()
            if n >= args.min_labeled and pos == 0:      # headline count 0; family_tiers.py lists
                c[t], c[f"{t}_source"] = "none", "no dev positives"   # default-rule hits to audit
                c[f"{t}_audit_rule"] = default[t]
                continue
            pick, src = None, "default"
            if n >= args.min_labeled and pos >= args.min_pos:
                pick, src = choose(s, t, args.min_recall), "phrase"
            elif n >= args.min_labeled and pos >= 1:      # few positives: must keep all of them
                pick, src = choose(s, t, 1.0), "phrase (few positives)"
            if pick is None and n >= args.min_labeled and pos >= 1 and s[s.tier == t].tp.max() > 0:
                # exclusions cap recall below the target: take the highest reachable recall,
                # then the highest precision
                st = s[s.tier == t].assign(order=s.rule.map({r: i for i, r in enumerate(RULES)}))
                st = st[(st.rule != "all") & ~st.rule.isin(OVERRIDE_ONLY)]
                pick = st.sort_values(["tp", "precision", "corpus_kept", "order"],
                                      ascending=[False, False, True, True]).iloc[0].rule
                src = "phrase (max reachable recall)"
            if pick is None and n >= args.min_labeled and pos >= 1:
                # positives exist but no rule keeps them (e.g. removed by a global exclusion):
                # treat like no positives rather than leaking the default rule's hits into tier 3
                c[t], c[f"{t}_source"] = "none", "positives unreachable"
                c[f"{t}_audit_rule"] = default[t]
                continue
            c[t] = pick or default[t]
            c[f"{t}_source"] = src if pick else "default"
        chosen[ph] = c
    for ph, ov in RULE_OVERRIDES.items():                  # user-approved overrides
        for t, rule in ov.items():
            chosen.setdefault(ph, {})[t] = rule
            chosen[ph][f"{t}_source"] = "user override"
            chosen[ph].pop(f"{t}_audit_rule", None)
    (ROOT / "config" / "chosen_rules.json").write_text(json.dumps(chosen, indent=1))

    show = []
    for ph, c in chosen.items():
        if ph.startswith("_"):
            continue
        for t in tiers:
            r = scores[(scores.phrase == ph) & (scores.rule == c[t]) & (scores.tier == t)].iloc[0]
            base = scores[(scores.phrase == ph) & (scores.rule == "all") & (scores.tier == t)].iloc[0]
            show.append({"phrase": ph, "n": int(n_lab[ph]), "tier": t, "rule": c[t],
                         "src": c[f"{t}_source"][0], "base_prec": round(base.precision or 0, 2),
                         "prec": round(r.precision or 0, 2), "recall": round(r.recall or 0, 2),
                         "kept": r.kept, "pos": r.pos})
    pd.set_option("display.width", 200)
    print("default rules:", default)
    print(pd.DataFrame(show).to_string(index=False))


if __name__ == "__main__":
    main()
