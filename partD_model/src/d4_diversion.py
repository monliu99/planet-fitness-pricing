"""Part D, step 4: Planet Fitness's price elasticity and diversion ratios (where lost members go).

Nested logit, for PF (j) and another option k, with D_j = 1/(1-sigma) - sigma/(1-sigma) s_j|g - s_j:
    own-price elasticity   e_jj = -alpha * p_j * D_j
    diversion to k, same nest   (sigma/(1-sigma) s_k|g + s_k) / D_j
    diversion to k, other nest  s_k / D_j
    diversion to no chain gym   s_0 / D_j
Diversion ratios don't depend on alpha, only on sigma and shares, so they are identified even though alpha is ~0.

Inputs: data/clean/estimation_panel.parquet, partD_model/_out/d3_estimates.csv
Run from the repo root: uv run --project partD_model partD_model/src/d4_diversion.py
Outputs: partD_model/_out/d4_diversion.csv, d4_elasticity.csv, d4_summary.md, d4_diversion.png
"""

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "partD_model" / "_out"
PF = "Planet Fitness"
WINDOW = (date(2025, 10, 1), date(2026, 9, 1))  # latest 12 full months
SIGMA_COL, ALPHA_COL = "4", "8"
NEW_HAVEN = "09170"


def diversion_one(mm: pd.DataFrame, sigma: float, share_col: str, s0_col: str) -> pd.Series:
    """Diversion from PF to every other brand and to the outside option in one market-month."""
    s = mm.set_index("brand")[share_col]
    nest = mm.set_index("brand")["nest"]
    g = nest[PF]
    s_g = s[nest == g].sum()
    s_jg = s[PF] / s_g
    D = 1 / (1 - sigma) - sigma / (1 - sigma) * s_jg - s[PF]
    out = {}
    for k in s.index.drop(PF):
        out[k] = ((sigma / (1 - sigma)) * s[k] / s_g + s[k]) / D if nest[k] == g else s[k] / D
    out["No chain gym"] = mm[s0_col].iloc[0] / D
    out["_D"] = D
    return pd.Series(out)


def pf_diversion(panel: pd.DataFrame, sigma: float, share_col="share", s0_col="s0") -> pd.DataFrame:
    """One row per PF market-month: diversion shares (columns = destinations) and PF's members as weight."""
    rows = []
    for (m, t), mm in panel.groupby(["county_fips_pr", "month"]):
        if PF not in set(mm["brand"]):
            continue
        r = diversion_one(mm, sigma, share_col, s0_col).to_dict()
        pf = mm[mm.brand == PF].iloc[0]
        r.update(county_fips_pr=m, month=t, pf_members=pf["members"], pf_price=pf["price"], pf_share=pf[share_col])
        rows.append(r)
    return pd.DataFrame(rows).fillna(0)


def group_destinations(div: pd.DataFrame, nests: dict) -> pd.DataFrame:
    dest = [c for c in div.columns if c in nests or c == "No chain gym"]
    w = div["pf_members"] / div["pf_members"].sum()
    by_brand = (div[dest].mul(w, axis=0)).sum()
    grouped = {
        "No chain gym": by_brand["No chain gym"],
        "Other budget chains": by_brand[[b for b in by_brand.index if nests.get(b) == "budget"]].sum(),
        "Premium chains": by_brand[[b for b in by_brand.index if nests.get(b) == "premium"]].sum(),
    }
    return pd.Series(grouped), by_brand.drop("No chain gym").sort_values(ascending=False)


def main() -> None:
    panel = pd.read_parquet(ROOT / "data" / "clean" / "estimation_panel.parquet")
    est = pd.read_csv(OUT / "d3_estimates.csv", dtype={"col": str}).set_index("col")
    sigma, sigma_se = est.loc[SIGMA_COL, ["sigma", "sigma_se"]]
    alpha, alpha_se = est.loc[ALPHA_COL, ["alpha", "alpha_se"]]
    alpha_hi = alpha + 1.96 * alpha_se  # most price-sensitive value inside the 95% CI
    sigma_lo, sigma_hi = max(sigma - 1.96 * sigma_se, 0.0), min(sigma + 1.96 * sigma_se, 0.95)
    nests = panel.groupby("brand")["nest"].first().to_dict()

    win = panel[(panel["month"] >= WINDOW[0]) & (panel["month"] <= WINDOW[1])].copy()
    win["share_2x"] = win["share"] / 2

    cases = {
        "Plain logit (sigma = 0)": dict(sigma=0.0),
        f"Nested logit (sigma = {sigma:.2f})": dict(sigma=sigma),
        f"Nested logit, sigma at 95% CI upper bound ({sigma_hi:.2f})": dict(sigma=sigma_hi),
        f"Nested logit (sigma = {sigma:.2f}), market = 2 x adults": dict(sigma=sigma, share_col="share_2x",
                                                                       s0_col="s0_2x"),
    }
    table, brand_tables, divs = {}, {}, {}
    for name, kw in cases.items():
        div = pf_diversion(win, **kw)
        divs[name] = div
        table[name], brand_tables[name] = group_destinations(div, nests)
    table = pd.DataFrame(table)
    brands = pd.DataFrame(brand_tables).fillna(0)
    brands = brands.sort_values(brands.columns[1], ascending=False)
    table.to_csv(OUT / "d4_diversion.csv")
    brands.to_csv(OUT / "d4_diversion_by_brand.csv")

    # Own-price elasticity of PF at its current price, member-weighted over the window
    main_div = divs[f"Nested logit (sigma = {sigma:.2f})"]
    w = main_div["pf_members"] / main_div["pf_members"].sum()
    D_bar = (main_div["_D"] * w).sum()
    p_bar = (main_div["pf_price"] * w).sum()
    el = pd.DataFrame({
        "alpha": [alpha, alpha_hi],
        "label": ["point estimate (col 8)", "95% CI bound (most price-sensitive)"],
    })
    el["pf_elasticity"] = -el["alpha"] * p_bar * D_bar
    el["pct_change_members_if_price_10_to_15"] = (np.exp(-el["alpha"] * 5 * D_bar) - 1)
    el.to_csv(OUT / "d4_elasticity.csv", index=False)

    # New Haven example, latest month
    nh = win[(win["county_fips_pr"] == NEW_HAVEN) & (win["month"] == WINDOW[1])]
    nh_div = diversion_one(nh, sigma, "share", "s0").drop("_D").sort_values(ascending=False)

    lines = [
        "# Part D: Planet Fitness price sensitivity and diversion",
        "",
        f"Built by `partD_model/src/d4_diversion.py`. Window: {WINDOW[0]:%b %Y} - {WINDOW[1]:%b %Y}, PF markets "
        f"weighted by PF members. sigma from column {SIGMA_COL} of `d3_estimates.md` ({sigma:.3f}, SE "
        f"{sigma_se:.3f}); alpha from column {ALPHA_COL} ({alpha:.4f} per $, SE {alpha_se:.4f}).",
        "",
        "## Where PF's lost members go (diversion ratios, share of members PF loses to a price rise)",
        "",
        "| Destination | " + " | ".join(table.columns) + " |",
        "|---|" + "---|" * len(table.columns),
    ]
    for dest, r in table.iterrows():
        lines.append(f"| {dest} | " + " | ".join(f"{v:.1%}" for v in r) + " |")
    lines += ["", "By brand (main nested logit):", "", "| Brand | Nest | Diversion |", "|---|---|---|"]
    for b, v in brands[f"Nested logit (sigma = {sigma:.2f})"].items():
        lines.append(f"| {b} | {nests[b]} | {v:.1%} |")
    lines += ["", f"New Haven (South Central CT, {WINDOW[1]:%b %Y}), main nested logit: "
              + ", ".join(f"{k} {v:.0%}" for k, v in nh_div.items() if v >= 0.005), "",
              "## PF own-price elasticity", "",
              f"At PF's average price over the window (${p_bar:.2f}) and the nested logit shares (D = {D_bar:.2f}):",
              "", "| alpha | Source | PF elasticity | Members after $10 -> $15 |", "|---|---|---|---|"]
    for r in el.itertuples():
        lines.append(f"| {r.alpha:.4f} | {r.label} | {r.pf_elasticity:.3f} | "
                     f"{r.pct_change_members_if_price_10_to_15:+.1%} |")
    lines += ["", "alpha <= 0 means no detectable price sensitivity; the CI bound is the largest sensitivity the "
              "data allow. Caveat: `price` is the new-member Classic price; existing members kept $10 and most "
              "PF members are on Black Card, so this is the response of total visits to the advertised price.", ""]
    (OUT / "d4_summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))

    chart(table, sigma, sigma_se)
    chart(table, sigma, sigma_se, slide=True)


def chart(table: pd.DataFrame, sigma: float, sigma_se: float, slide: bool = False) -> None:
    """Report version (d4_diversion.png) or slide version (d4_diversion_slide.png: shorter text, larger type)."""
    sys.path.insert(0, r"C:\Users\holly\.claude\skills\plot-style")
    try:
        import plot_style as ps
    except ImportError:
        print("plot_style helper not found; skipping the chart")
        return
    logit = table.iloc[:, 0]
    nested = table.iloc[:, 1]
    order = nested.sort_values().index  # largest at the top
    if slide:
        chart = ps.Chart(
            title="Where Planet Fitness's lost members would go",
            subtitle="Diversion ratio: % of members PF loses to a price increase going to each alternative, "
                     "Oct 2025 – Sep 2026.",
            source="Advan (Dewey), chain prices, SEC filings, ACS; team estimates",
            note=f"Nested logit σ = {sigma:.2f}; plain logit σ = 0. \"No chain gym\" includes independents.",
            size=(6.6, 5.4),
        )
    else:
        chart = ps.Chart(
        title="Where Planet Fitness's lost members would go",
        entity="CT + NY",
        subtitle="Diversion ratio¹: share of the members Planet Fitness loses to a price increase that go to "
                 "each alternative, average over its markets, Oct 2025 – Sep 2026.",
        source="Advan foot traffic (Dewey); chain prices and SEC filings; ACS 5-year; team estimates",
        credit="MGT 634 ESAI final project",
        note=f"Nested logit with budget (≤ $25/month) and premium nests, σ = {sigma:.2f} (SE {sigma_se:.2f}), "
             "rival clubs in the nest as instrument. Plain logit sets σ = 0. Market = county adults; "
             "\"no chain gym\" includes independent gyms.",
        footnotes=[("Diversion ratio", "Of members who leave Planet Fitness after a price increase, the "
                    "percentage choosing each alternative. In a nested logit it depends on σ and market shares, "
                    "not on price sensitivity.")],
        size=(10, 6.5),
    )
    fs = 12 if slide else 10
    ax = chart.ax
    y = np.arange(len(order))
    h = 0.36
    ax.barh(y + h / 2, nested[order], height=h, color=ps.ACCENT)
    ax.barh(y - h / 2, logit[order], height=h, color=ps.MUTED)
    for i, dest in enumerate(order):
        top = i == len(order) - 1
        ax.text(nested[dest] + 0.008, i + h / 2, f"{nested[dest]:.0%}" + ("  nested logit" if top else ""),
                va="center", color=ps.ACCENT, fontsize=fs)
        ax.text(logit[dest] + 0.008, i - h / 2, f"{logit[dest]:.0%}" + ("  plain logit" if top else ""),
                va="center", color=ps.MUTED_TEXT, fontsize=fs)
    ax.set_yticks(y, order)
    ax.tick_params(axis="y", length=0, labelsize=fs + 1, colors=ps.TEXT)
    ax.set_xticks([])
    ax.grid(False)
    ax.set_xlim(0, max(nested.max(), logit.max()) * (1.45 if slide else 1.3))
    for s in ax.spines.values():
        s.set_visible(False)
    chart.save(OUT / ("d4_diversion_slide.png" if slide else "d4_diversion.png"))


if __name__ == "__main__":
    main()
