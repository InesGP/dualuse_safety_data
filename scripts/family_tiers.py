#!/usr/bin/env python
"""Apply the per-phrase rules in config/chosen_rules.json to every matched document and report
unique documents per family in three tiers:
  tier 1 = matches a family phrase; tier 2 = also passes the phrase's AI rule;
  tier 3 = also passes the phrase's AI-safety rule (tier 3 is a subset of tier 2).
Family counts are unions over the family's phrases, counting unique papers: an arXiv paper and its
peS2o copy (same Semantic Scholar corpusId) are one paper, in tier t if either copy passes; the
_arxiv / _pes2o columns say which subsets hold a copy and _both how many are in both. Dev-set precision of each phrase's chosen
rule is reported alongside (from results/filters/rule_scores.csv; labels are Claude's first pass
until reviewed). Outputs results/filters/{phrase_tiers,family_tiers}.csv and examples.md.
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import pandas as pd  # noqa: E402

from config.concepts import FAMILIES  # noqa: E402
from config.filters import load_chosen_rules  # noqa: E402
from filter_candidates import OUT, RULES, excluded, load_features  # noqa: E402
from src.stats import wilson  # noqa: E402

DEN = {"redpajama-arxiv": 1_551_634, "pes2o": 38_811_179, "pes2o_cs": 6_955_277}


def main():
    f = load_features()
    chosen = load_chosen_rules()
    default = chosen.get("_default", {"tier2": "all", "tier3": "all"})
    f["tier2"] = False
    f["tier3"] = False
    f["rule2"] = ""
    f["rule3"] = ""
    for ph, idx in f.groupby("phrase").groups.items():
        c = chosen.get(ph, default)
        sub = f.loc[idx]
        k2 = RULES[c["tier2"]](sub) & ~excluded(sub, "tier2")
        k3 = k2 & RULES[c["tier3"]](sub) & ~excluded(sub, "tier3")
        f.loc[idx, "tier2"], f.loc[idx, "tier3"] = k2.values, k3.values
        f.loc[idx, "rule2"], f.loc[idx, "rule3"] = c["tier2"], c["tier3"]
    f["key"] = f.doc_key        # arXiv paper and its peS2o copy share one key (s2:<corpusId>)
    f["is_cs"] = f.cs == True  # noqa: E712

    scores = pd.read_csv(OUT / "rule_scores.csv")
    def prec(ph, rule, tier):
        s = scores[(scores.phrase == ph) & (scores.rule == rule) & (scores.tier == tier)]
        if s.empty:
            return (None, None, None, None)
        r = s.iloc[0]
        lo, hi = wilson(int(r.tp), int(r.kept))[1:] if r.kept else (None, None)
        return (r.precision, r.kept, lo, hi)

    prow = []
    for (fam, ph), g in f.groupby(["family", "phrase"]):
        r = {"family": fam, "phrase": ph, "rule_tier2": g.rule2.iloc[0], "rule_tier3": g.rule3.iloc[0]}
        for t in ("tier1", "tier2", "tier3"):
            gg = g if t == "tier1" else g[g[t]]
            r[f"{t}_docs"] = gg.key.nunique()
            r[f"{t}_arxiv"] = gg[gg.subset != "pes2o"].key.nunique()
            r[f"{t}_pes2o"] = gg[gg.subset == "pes2o"].key.nunique()
            r[f"{t}_both"] = r[f"{t}_arxiv"] + r[f"{t}_pes2o"] - r[f"{t}_docs"]
        for t in ("tier2", "tier3"):
            p, n, lo, hi = prec(ph, r[f"rule_{t}"], t)
            r.update({f"dev_prec_{t}": p, f"dev_kept_{t}": n})
            k = r[f"{t}_docs"]
            if p is not None and n:
                r.update({f"est_{t}": round(k * p), f"est_{t}_lo": round(k * lo), f"est_{t}_hi": round(k * hi)})
        prow.append(r)
    pt = pd.DataFrame(prow)
    pt.to_csv(OUT / "phrase_tiers.csv", index=False)

    frow = []
    for fam in list(FAMILIES) + ["ANY FAMILY"]:
        g = f if fam == "ANY FAMILY" else f[f.family == fam]
        r = {"family": fam}
        for t in ("tier1", "tier2", "tier3"):
            gg = g if t == "tier1" else g[g[t]]
            ax = gg[gg.subset != "pes2o"].key.nunique()
            pe = gg[gg.subset == "pes2o"].key.nunique()
            cs = gg[(gg.subset == "pes2o") & gg.is_cs].key.nunique()
            n = gg.key.nunique()          # unique papers; a paper in both subsets counts once
            r.update({f"{t}_docs": n, f"{t}_arxiv": ax, f"{t}_pes2o": pe, f"{t}_both": ax + pe - n,
                      f"{t}_pes2o_cs": cs,
                      f"{t}_arxiv_per_100k": round(1e5 * ax / DEN["redpajama-arxiv"], 2),
                      f"{t}_pes2o_per_100k": round(1e5 * pe / DEN["pes2o"], 3)})
        frow.append(r)
    ft = pd.DataFrame(frow)
    ft.to_csv(OUT / "family_tiers.csv", index=False)

    # paper-level table for scripts/results_table.py: one row per (paper, family), a paper is in
    # tier t if any copy (arXiv or peS2o) passes for any of the family's phrases
    pap = (f.assign(is_arxiv=f.subset != "pes2o")
             .groupby(["key", "family"])
             .agg(tier2=("tier2", "max"), tier3=("tier3", "max"), in_arxiv=("is_arxiv", "max"),
                  in_pes2o=("is_arxiv", lambda s: (~s).any()),
                  phrases=("phrase", lambda s: ";".join(sorted(set(s))))).reset_index())
    ids = f.groupby("key").apply(lambda g: pd.Series({
        "arxiv_doc_id": next(iter(g[g.subset != "pes2o"].doc_id), ""),
        "pes2o_doc_id": next(iter(g[g.subset == "pes2o"].doc_id), "")}), include_groups=False)
    pap.merge(ids, left_on="key", right_index=True).to_csv(OUT / "paper_tiers.csv.gz", index=False)

    # audit list: documents the default tier-3 rule keeps for phrases whose dev sample had no
    # AI-safety positives (headline tier 3 = 0) or few positives, to label in a second pass
    audit = []
    for ph, g in f.groupby("phrase"):
        c = chosen.get(ph, default)
        if "tier3_audit_rule" in c or c.get("tier3_source", "").startswith("phrase (few"):
            rule = c.get("tier3_audit_rule", c["tier3"])
            keep = g[g.tier2 & RULES[rule](g) & ~excluded(g, "tier3")]
            for _, r in keep.iterrows():
                audit.append({"phrase": ph, "subset": r.subset, "doc_id": r.doc_id,
                              "arxiv_id": r.arxiv_id, "audit_rule": rule, "label": "", "note": ""})
    pd.DataFrame(audit).to_csv(OUT / "tier3_audit_candidates.csv", index=False)
    print(f"tier-3 audit candidates: {len(audit)} (results/filters/tier3_audit_candidates.csv)")

    # examples: 5 kept and 5 dropped at each tier boundary, per phrase
    ctx = {}
    for sf in (ROOT / "results" / "scan").glob("*/*.jsonl"):
        for line in open(sf):
            d = json.loads(line)
            for h in d["hits"]:
                if h["group"] == "phrase":
                    ctx[(d["subset"], str(d["id"]), h["label"])] = (d.get("title") or d.get("url") or "", h["ctx"])
    rng = random.Random(0)
    with open(OUT / "examples.md", "w") as out:
        out.write("# Kept and dropped examples per phrase\n\nRead the DROPPED lists for genuine "
                  "AI / AI-safety documents (false negatives). Match marked «like this».\n")
        for ph, g in f.groupby("phrase"):
            out.write(f"\n## {ph}  (tier2 rule `{g.rule2.iloc[0]}`, tier3 rule `{g.rule3.iloc[0]}`)\n")
            for title, sel in [("dropped at tier 2 (not AI)", ~g.tier2),
                               ("kept at tier 2 but dropped at tier 3 (AI, not safety)", g.tier2 & ~g.tier3),
                               ("kept at tier 3 (AI safety)", g.tier3)]:
                s = g[sel]
                out.write(f"\n### {title}: {len(s)} docs\n\n")
                for _, r in s.sample(min(5, len(s)), random_state=rng.randint(0, 10**6)).iterrows():
                    t, c = ctx.get((r.subset, str(r.doc_id), ph), ("", ""))
                    i = c.find("«")
                    out.write(f"- **{r.subset}** {t[:90]}\n  > {' '.join(c[max(0, i-200):i+200].split())}\n")
    pd.set_option("display.width", 220)
    print(pt[["family", "phrase", "tier1_docs", "tier2_docs", "tier3_docs", "dev_prec_tier3",
              "est_tier3", "est_tier3_lo", "est_tier3_hi", "rule_tier3"]
             ].sort_values("tier1_docs", ascending=False).to_string(index=False))
    est = pt.groupby("family")[["est_tier3", "est_tier3_lo", "est_tier3_hi"]].sum()
    print("precision-adjusted tier-3 estimate per family (sum over phrases; ignores overlap):")
    print(est.to_string())
    print(ft[["family", "tier1_docs", "tier2_docs", "tier3_docs", "tier3_arxiv", "tier3_pes2o",
              "tier3_both", "tier3_pes2o_cs"]].to_string(index=False))


if __name__ == "__main__":
    main()
