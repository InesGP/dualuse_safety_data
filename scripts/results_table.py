#!/usr/bin/env python
"""Final results table: unique AI-safety papers per concept family and tier, as rates of the
three denominators in results/final/denominators.csv (scripts/scholarly_denominators.py).

Numerators come from results/filters/paper_tiers.csv.gz (scripts/family_tiers.py): one row per
unique paper (an arXiv paper and its peS2o copy are one paper). A paper's tokens are the OLMo
tokens of its arXiv copy if it has one, else of its peS2o copy (data/candidates/tokens.csv.gz,
scripts/tokenize_candidates.py) -- the same copy the D3 denominator keeps.
Tier-3 precision-adjusted estimates are the per-phrase sums from results/filters/phrase_tiers.csv
(dev-set precision x kept papers; ignores overlap between phrases).

Writes results/final/results_table.{csv,md} (plain ratios) and results_table_ppm.md (parts per
million). Refreshes the generated blocks (between <!-- name:start/end --> markers) of the
top-level README.md (ppm table) and results/final/README.md (full table, headline, per-phrase table).
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

import pandas as pd  # noqa: E402

from config.concepts import FAMILIES  # noqa: E402

OUT = ROOT / "results" / "final"
FLT = ROOT / "results" / "filters"


def main():
    den = pd.read_csv(OUT / "denominators.csv").set_index("denominator")
    D1, D2, D3 = (den.loc[k] for k in ("D1 total corpus documents", "D2 total scholarly documents",
                                       "D3 total scholarly tokens"))
    pap = pd.read_csv(FLT / "paper_tiers.csv.gz", dtype={"arxiv_doc_id": str, "pes2o_doc_id": str})
    tok = pd.read_csv(ROOT / "data" / "candidates" / "tokens.csv.gz", dtype={"id": str})
    tax = tok[tok.subset != "pes2o"].set_index("id").n_tokens
    tpe = tok[tok.subset == "pes2o"].set_index("id").n_tokens
    pap["tokens"] = pap.arxiv_doc_id.map(tax).fillna(pap.pes2o_doc_id.map(tpe))
    missing = pap.tokens.isna().sum()
    assert missing == 0, f"{missing} papers without token counts"

    anyfam = (pap.groupby("key").agg(tier2=("tier2", "max"), tier3=("tier3", "max"),
                                     in_arxiv=("in_arxiv", "max"), in_pes2o=("in_pes2o", "max"),
                                     tokens=("tokens", "first")).reset_index()
              .assign(family="ANY FAMILY"))
    allp = pd.concat([pap, anyfam])
    pt = pd.read_csv(FLT / "phrase_tiers.csv")
    est = pt.groupby("family")[["est_tier3", "est_tier3_lo", "est_tier3_hi"]].sum()

    rows = []
    for fam in list(FAMILIES) + ["ANY FAMILY"]:
        g = allp[allp.family == fam]
        for tier, sel in (("1 phrase match", g.index == g.index), ("2 AI/ML", g.tier2),
                          ("3 AI safety", g.tier3)):
            s = g[sel]
            n, t = len(s), float(s.tokens.sum())
            r = {"family": fam, "tier": tier, "papers": n,
                 "arxiv_copy": int(s.in_arxiv.sum()), "pes2o_copy": int(s.in_pes2o.sum()),
                 "both": int((s.in_arxiv & s.in_pes2o).sum()),
                 "tokens_M": round(t / 1e6, 2),
                 # plain ratios (fractions), no scaling
                 "papers_over_D1": n / D1.value,
                 "papers_over_D2": n / D2.value,
                 "papers_over_D2_lo": n / D2.hi, "papers_over_D2_hi": n / D2.lo,
                 "tokens_over_D3": t / D3.value,
                 "tokens_over_D3_lo": t / D3.hi, "tokens_over_D3_hi": t / D3.lo}
            if tier.startswith("3") and fam in est.index:
                e = est.loc[fam]
                r.update({"papers_precision_adjusted": int(e.est_tier3),
                          "papers_precision_adjusted_lo": int(e.est_tier3_lo),
                          "papers_precision_adjusted_hi": int(e.est_tier3_hi)})
            rows.append(r)
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "results_table.csv", index=False)

    def fmt(x, d):
        return f"{x:,.{d}f}"
    # display table: the any-family tier-3 row becomes "AI Safety Aggregate" and goes first; the
    # any-family tier-1/2 rows are left out (they stay in results_table.csv)
    agg = t[(t.family == "ANY FAMILY") & t.tier.str.startswith("3")].assign(family="AI Safety Aggregate")
    t = pd.concat([agg, t[t.family != "ANY FAMILY"]])
    lines = ["| Family | Tier | Unique papers | Tokens (M) | "
             "papers / D1 (corpus docs) | papers / D2 (scholarly docs) | tokens / D3 (scholarly tokens) |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for _, r in t.iterrows():
        pa = f"{r.papers:,}"
        if pd.notna(r.get("papers_precision_adjusted")):
            pa += (f" (adj. {int(r.papers_precision_adjusted):,}; "
                   f"{int(r.papers_precision_adjusted_lo):,}-{int(r.papers_precision_adjusted_hi):,})")
        lines.append(f"| {r.family} | {r.tier} | {pa} | {fmt(r.tokens_M, 1)} | "
                     f"{r.papers_over_D1:.3e} | {r.papers_over_D2:.3e} | {r.tokens_over_D3:.3e} |")
    md = "\n".join(lines)
    (OUT / "results_table.md").write_text(md + "\n")

    # same table in parts per million (ratio x 10^6), embedded in the top-level README.md
    def ppm(x):
        v = x * 1e6
        return f"{v:,.3f}" if v < 10 else f"{v:,.1f}"
    # README version: tier-3 (AI safety) rows only
    lines = ["| Family | AI-safety papers | Tokens (M) | "
             "papers / D1, ppm | papers / D2, ppm | tokens / D3, ppm |",
             "|---|---:|---:|---:|---:|---:|"]
    for _, r in t[t.tier.str.startswith("3")].iterrows():
        lines.append(f"| {r.family} | {r.papers:,} | {fmt(r.tokens_M, 1)} | "
                     f"{ppm(r.papers_over_D1)} | {ppm(r.papers_over_D2)} | {ppm(r.tokens_over_D3)} |")
    md_ppm = "\n".join(lines)
    (OUT / "results_table_ppm.md").write_text(md_ppm + "\n")
    fill(ROOT / "README.md", "results-table", md_ppm)

    # folder README (results/final/README.md): full table, headline, per-phrase rules and counts
    fr = OUT / "README.md"
    fill(fr, "full-table", md)
    a = t[t.family == "AI Safety Aggregate"].iloc[0]
    fill(fr, "headline",
         f"- **{a.papers:,} unique AI-safety papers**: {a.arxiv_copy:,} with an arXiv copy, "
         f"{a.pes2o_copy:,} with a peS2o copy, {a.both:,} in both.\n"
         f"- Ratios: papers / D1 = {a.papers_over_D1:.3e}, papers / D2 = {a.papers_over_D2:.3e}, "
         f"and tokens / D3 = {a.tokens_over_D3:.3e} ({a.tokens_M:,.1f} M tokens).")
    pt = pt.set_index("phrase")
    rows = ["| Family | Phrase | Tier 1 | Tier 2 | Tier 3 | Tier-2 / tier-3 rule | Dev precision (tier 3) |",
            "|---|---|---:|---:|---:|---|---:|"]
    for fam, phs in FAMILIES.items():
        for ph in phs:
            if ph not in pt.index:
                rows.append(f"| {fam} | {ph} | 0 | – | – | – | – |")
                continue
            r = pt.loc[ph]
            prec = "" if pd.isna(r.dev_prec_tier3) else f"{r.dev_prec_tier3:.2f}"
            rows.append(f"| {fam} | {ph} | {r.tier1_docs:,} | {r.tier2_docs:,} | {r.tier3_docs:,} | "
                        f"`{r.rule_tier2}` / `{r.rule_tier3}` | {prec} |".replace("|abstract", "\\|abstract"))
    fill(fr, "phrase-table", "\n".join(rows))
    print(md_ppm)


def fill(path, name, content):
    """replace the text between <!-- name:start --> and <!-- name:end --> in a README."""
    a, b = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    txt = path.read_text()
    if a in txt and b in txt:
        path.write_text(txt[:txt.index(a) + len(a)] + "\n" + content + "\n" + txt[txt.index(b):])


if __name__ == "__main__":
    main()
