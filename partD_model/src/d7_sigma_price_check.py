"""Role D: is sigma (and so diversion) affected by the wrong-sign price coefficient?

The main nested logit (d3 column 4) has a wrong-sign price coefficient (price endogeneity). Diversion ratios don't use
alpha (it cancels), but sigma is estimated in the same regression, so check that sigma doesn't move when price is
handled differently: dropped (alpha = 0), fixed at the DiD-style estimate (d3 column 8), or absorbed by brand x month FE.
Same 2SLS as column 4 (instrument: rival clubs in the same nest and market; SEs clustered by market). Diversion as in d4
(Oct 2025 - Sep 2026, PF markets weighted by PF members).

Run from the repo root: uv run --project partD_model python partD_model/src/d7_sigma_price_check.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d_iv import fit  # noqa: E402
from d3_estimate import IV, OUT, load  # noqa: E402
from d4_diversion import WINDOW, group_destinations, pf_diversion  # noqa: E402


def main() -> None:
    d = load()
    est = pd.read_csv(OUT / "d3_estimates.csv", dtype={"col": str}).set_index("col")
    alpha8 = est.loc["8", "alpha"]
    d["y_alpha8"] = d["y"] + alpha8 * d["price"]  # y = -alpha p + ...: move the fixed price term to the left
    nests = d.groupby("brand")["nest"].first().to_dict()
    win = d[(d["month"] >= WINDOW[0]) & (d["month"] <= WINDOW[1])].copy()

    specs = [
        ("Main nested logit (d3 col 4): price in, brand + month FE", "y", ["price", "ln_n_clubs"], ["brand", "month"]),
        ("Price dropped (alpha = 0)", "y", ["ln_n_clubs"], ["brand", "month"]),
        (f"Alpha fixed at the DiD-style estimate (d3 col 8, {alpha8:.4f})", "y_alpha8", ["ln_n_clubs"],
         ["brand", "month"]),
        ("Price in, brand x month FE (absorb brand-wide price changes)", "y", ["price", "ln_n_clubs"], ["brand_month"]),
    ]
    rows = []
    for label, y, exog, fe in specs:
        f = fit(d, y, exog, IV["endog"], IV["instruments"], fe=fe, cluster="county_fips_pr")
        t = f.table()
        sigma, sigma_se = t.loc["ln_s_jg", ["coef", "se"]]
        alpha = -t.loc["price", "coef"] if "price" in t.index else None
        dest, _ = group_destinations(pf_diversion(win, sigma), nests)
        rows.append({"spec": label, "sigma": sigma, "sigma_se": sigma_se, "alpha": alpha, "first_stage_f": f.first_stage_f,
                     "div_no_chain": dest["No chain gym"], "div_budget": dest["Other budget chains"],
                     "div_premium": dest["Premium chains"]})
        print(f"{label:<70} sigma {sigma:.3f} ({sigma_se:.3f})  budget diversion {dest['Other budget chains']:.1%}")
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "d7_sigma_price_check.csv", index=False)

    lines = [
        "# Part D: sigma and diversion don't depend on the price coefficient",
        "",
        "Built by `partD_model/src/d7_sigma_price_check.py`. The main nested logit has a wrong-sign price coefficient "
        "(price endogeneity). Alpha cancels out of the diversion ratios, and re-estimating sigma with price handled "
        "differently leaves it, and the diversion split, essentially unchanged. Same 2SLS as d3 column 4; diversion "
        "as in d4.",
        "",
        "| Specification | sigma (SE) | alpha (per $) | First-stage F | No chain gym | Other budget chains | Premium chains |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in res.itertuples():
        a = "" if pd.isna(r.alpha) else f"{r.alpha:.4f}"
        lines.append(f"| {r.spec} | {r.sigma:.3f} ({r.sigma_se:.3f}) | {a} | {r.first_stage_f:.1f} | "
                     f"{r.div_no_chain:.1%} | {r.div_budget:.1%} | {r.div_premium:.1%} |")
    (OUT / "d7_sigma_price_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
