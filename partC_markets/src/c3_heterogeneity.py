"""Part C, step 3 (slide 6): did PF's price increase move visits differently by market income or competition?

Same model as Coley's event study, imported from partB_visits/src/b4_event_study.py so the numbers line up with
slide 5: log visits on PF x after-the-price-change, with club, month and chain x calendar-month fixed effects,
transition months dropped, and one post dummy per region (NYC DMA from Jan 2024, rest of CT + NY from Jul 2024).
Here each region's post dummy is split by the PF club's market group:

    log(v_it) = sum_r sum_g b_rg * Post_r,it * 1[group(i) = g] + club FE + month FE + chain x calendar-month FE

Groups come from data/clean/market_county_month.parquet in Nov 2023, before either price change, so later
openings and closures (e.g. Blink's) can't move clubs between groups:
    income       median household income of the club's county (ACS 2019-23)
    competition  budget rival clubs in the county (Blink, Crunch, Edge, Retro; PF's own clubs excluded)
    all_gyms     every other gym in the county, including independents (robustness)
"Higher" = above the median across PF clubs in the same region; "lower" = at or below it. The medians are taken
within each region because NYC-area PF clubs are in much richer and more crowded markets than the rest.

Specifications
    baseline                  Coley's fixed effects, SEs clustered by club (as on slide 5)
    SEs clustered by market   groups differ only across markets (15 NYC-area, 32 elsewhere), so this is the
                              honest uncertainty for a gap between groups. Used for the chart.
    group x month FE          PF compared with competitors in the same region and group each month
    control without Blink     Blink went bankrupt in Aug 2024 and is concentrated in NYC's boroughs
    NYC test window           NYC-area PF months Jan-Jun 2024 only (before Blink's bankruptcy and the Black
                              Card test); the rest of CT + NY is unchanged
    without duplicate clubs   drops the 62 Advan locations Holly found listed twice (Part D); groups and their
                              cut-offs are recomputed on the remaining clubs

Outputs: partC_markets/_out/c3_heterogeneity_table.csv, c3_heterogeneity.png, c3_summary.md
Run from the repo root:  uv run --project partC_markets partC_markets/src/c3_heterogeneity.py
"""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partB_visits" / "src"))
import b4_event_study as b4  # noqa: E402

OUT = ROOT / "partC_markets" / "_out"
REF_MONTH = pd.Timestamp("2023-11-01")   # groups measured before the Dec 2023 NYC test
BASE_FE = ["club_id", "month", b4.SEASON]
REGIONS = {"dma": "NYC area", "rest": "Rest of CT + NY"}
DIMENSIONS = {
    "income": dict(col="median_income", low="Lower-income markets", high="Higher-income markets"),
    "competition": dict(col="budget_rivals", low="Fewer budget rivals", high="More budget rivals"),
    "all_gyms": dict(col="all_rivals", low="Fewer gyms of any kind", high="More gyms of any kind"),
}
SPECS = {
    "baseline": dict(fe="base", cluster="club_id"),
    "SEs clustered by market": dict(fe="base", cluster="county_fips_pr"),
    "group x month FE": dict(fe="group_month", cluster="county_fips_pr"),
    # Blink (bankrupt Aug 2024) is concentrated in NYC's boroughs; its closures could flatter the control there
    "control without Blink": dict(fe="base", cluster="county_fips_pr", sample="no_blink"),
    # Jan-Jun 2024 only for NYC-area PF: before Blink's bankruptcy and PF's $29.99 Black Card test
    "NYC test window (Jan-Jun 2024)": dict(fe="base", cluster="county_fips_pr", sample="dma_test_window"),
    # Advan lists some clubs twice (an old and a new record, both active); Holly drops one of each pair in Part D
    "without duplicate clubs": dict(fe="base", cluster="county_fips_pr", sample="no_duplicates"),
}
CHART_SPEC = "SEs clustered by market"
COLEY = {"post_dma": -0.0022139, "post_rest": 0.093161}   # partB_visits/_out/b_did_table.csv, baseline

# Holly's duplicate list (partD_model/_out/d1_duplicate_clubs.csv). Until her PR reaches main, a copy sits in aux/;
# when both exist they must match. DROP_DUPLICATES = True drops them from every specification (use it if slide 5
# moves to the de-duplicated sample; the check against Coley's numbers is then skipped). False keeps slide 5's
# sample and reports the de-duplicated version as one more check.
DROP_DUPLICATES = False
DUPLICATE_FILES = [ROOT / "partD_model" / "_out" / "d1_duplicate_clubs.csv",
                   ROOT / "partC_markets" / "aux" / "d1_duplicate_clubs_from_D.csv"]


def duplicate_ids() -> set[str]:
    """Club ids Holly drops as duplicates (keep == False)."""
    lists = [pd.read_csv(p, dtype={"club_id": str}) for p in DUPLICATE_FILES if p.exists()]
    assert lists, f"duplicate list not found: {DUPLICATE_FILES}"
    ids = [set(x.loc[~x["keep"].astype(bool), "club_id"]) for x in lists]
    assert all(i == ids[0] for i in ids), "Holly's duplicate list changed: refresh the copy in partC_markets/aux/"
    return ids[0]


def load() -> pd.DataFrame:
    v = pd.read_parquet(ROOT / "data" / "clean" / "visits_club_month.parquet",
                        columns=["club_id", "brand", "county_fips", "county_fips_pr", "nyc_dma", "month",
                                 "visits", "full_month"])
    d = b4.load_month_frame(v)
    m = pd.read_parquet(ROOT / "data" / "clean" / "market_county_month.parquet")
    m["month"] = pd.to_datetime(m["month"])
    ref = m[m["month"] == REF_MONTH].assign(
        budget_rivals=lambda x: x["n_budget_clubs"] - x["n_pf_clubs"],
        all_rivals=lambda x: x["n_all_gyms"] - x["n_pf_clubs"],
    )[["county_fips_pr", "median_income", "budget_rivals", "all_rivals"]]
    d = d.merge(ref, on="county_fips_pr", how="left", validate="m:1")
    assert d[["median_income", "budget_rivals", "all_rivals"]].notna().all().all(), "clubs without market data"
    return d


def add_groups(d: pd.DataFrame, col: str) -> tuple[pd.DataFrame, pd.Series]:
    """Flag clubs above the median PF club in their region; split each region's post dummy by the flag."""
    pf_clubs = d[d["pf"] == 1].drop_duplicates("club_id")
    medians = pf_clubs.groupby("region")[col].median()
    d = d.assign(high=d[col] > d["region"].map(medians))
    for r in REGIONS:
        d[f"post_{r}_low"] = d[f"post_{r}"] * (~d["high"])
        d[f"post_{r}_high"] = d[f"post_{r}"] * d["high"]
    d["group_month"] = d["region"] + "_" + d["high"].map({True: "high", False: "low"}) + "_" + \
        d["month"].dt.strftime("%Y-%m")
    return d, medians


TERMS = [f"post_{r}_{g}" for r in REGIONS for g in ("low", "high")]


def contrast(r: pd.DataFrame, plus: str, minus: str) -> dict:
    """plus - minus with its clustered SE, t(G-1) p-value and 95% CI."""
    a = r["term"].map({plus: 1.0, minus: -1.0}).fillna(0.0).to_numpy()
    b, se, G = a @ r["coef"].to_numpy(), np.sqrt(a @ r.attrs["V"] @ a), r.attrs["G"]
    t = stats.t.ppf(0.975, G - 1)
    return dict(coef=b, se=se, p=2 * stats.t.sf(abs(b / se), G - 1), ci_lo=b - t * se, ci_hi=b + t * se)


def estimate(d: pd.DataFrame, dim: str, spec: str) -> pd.DataFrame:
    cfg = SPECS[spec]
    if cfg.get("sample") == "no_duplicates":   # before grouping, so the PF-club medians use the same clubs
        d = d[~d["club_id"].isin(duplicate_ids())]
    g, medians = add_groups(d, DIMENSIONS[dim]["col"])
    s = g[~g["transition"]]
    if cfg.get("sample") == "no_blink":
        s = s[s["brand"] != "Blink"]
    elif cfg.get("sample") == "dma_test_window":
        s = s[~((s["cohort"] == "dma") & (s["et"] > b4.TEST_END))]
    fes = BASE_FE if cfg["fe"] == "base" else ["club_id", "group_month", b4.SEASON]
    r = b4.feols(s, "logv", TERMS, fes, cfg["cluster"])
    assert list(r["term"]) == TERMS, f"{dim}/{spec}: a group term was absorbed: {list(r['term'])}"
    pf = s[s["pf"] == 1].drop_duplicates("club_id")
    rows = []
    for reg in REGIONS:
        for grp in ("low", "high"):
            row = r[r["term"] == f"post_{reg}_{grp}"].iloc[0]
            clubs = pf[(pf["region"] == reg) & (pf["high"] == (grp == "high"))]
            rows.append(dict(term=row["term"], region=reg, group=grp, coef=row["coef"], se=row["se"], p=row["p"],
                             ci_lo=row["ci_lo"], ci_hi=row["ci_hi"], n_pf_clubs=len(clubs),
                             n_markets=clubs["county_fips_pr"].nunique()))
        rows.append(dict(term=f"post_{reg}_high - low", region=reg, group="high - low",
                         **contrast(r, f"post_{reg}_high", f"post_{reg}_low")))
    out = pd.DataFrame(rows)
    out["median_pf_club"] = out["region"].map(medians)
    for c in ("coef", "ci_lo", "ci_hi"):
        out[c.replace("coef", "pct").replace("ci_", "pct_")] = b4.pct(out[c])
    return out.assign(spec=spec, dimension=dim, n_obs=r["n_obs"].iloc[0], clusters=r.attrs["G"],
                      fe=" + ".join(fes), cluster=cfg["cluster"])


def check_matches_coley(d: pd.DataFrame) -> None:
    r = b4.feols(d[~d["transition"]], "logv", b4.POOLED, BASE_FE)
    for term, coef in COLEY.items():
        got = r.loc[r["term"] == term, "coef"].item()
        assert abs(got - coef) < 1e-5, f"{term}: {got:.6f} vs Coley's {coef:.6f} - data or code changed"
    print("Reproduces Coley's baseline DiD (slide 5):",
          ", ".join(f"{t} {b4.pct(c):+.1f}%" for t, c in COLEY.items()))


def signed(x: float) -> str:
    """+1.5% / \u22124.5% with a true minus sign, matching the axis tick labels."""
    return f"{x:+.1f}%".replace("-", "\u2212")


# Chart style: the team deck's (Coley's B_slides_4_5.pptx, as in Holly's d6_charts_coley_style.py): Calibri, purple
# points, a pink "price hit would show here" zone, yellow callouts. Sized to drop into slide 6 at 7.6 x 3.9 in.
PURPLE, LIGHT_PURPLE, MID_PURPLE = "#5B2A86", "#C3B1D9", "#9F86C0"
ZONE, RED, YELLOW, GOLD, TEXT, GRAY = "#F9EDED", "#C0392B", "#FFF1C2", "#E0A800", "#1B1B1A", "#666666"
PANEL_TITLES = {"dma": "NYC metro area\n$14.99 from mid-Dec 2023", "rest": "Rest of CT + NY\n$15 from Jun 28, 2024"}
ROW_LABELS = {("income", "low"): "Lower income", ("income", "high"): "Higher income",
              ("competition", "low"): "Fewer budget rivals", ("competition", "high"): "More budget rivals"}
ROW_Y = {("income", "low"): 4.0, ("income", "high"): 3.35, ("competition", "low"): 1.95,
         ("competition", "high"): 1.3}
HEADER_Y = {"income": 4.6, "competition": 2.55}
LINE_SEGMENTS = [(0.15, 2.33), (2.77, 4.38)]


def use_calibri() -> None:
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    for folder in ("C:/Windows/Fonts", "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts",
                   os.path.expanduser("~/Library/Fonts"), "/Library/Fonts"):
        for f in ("Calibri.ttf", "calibri.ttf", "Calibrib.ttf", "calibrib.ttf"):
            if (Path(folder) / f).exists():
                font_manager.fontManager.addfont(str(Path(folder) / f))
    plt.rcParams.update({"font.family": ["Calibri", "DejaVu Sans"], "font.size": 11,
                         "text.color": TEXT, "axes.edgecolor": "#888888", "axes.labelcolor": TEXT,
                         "xtick.color": TEXT, "ytick.color": TEXT})


def chart(table: pd.DataFrame, path: Path, crowded_names: list[str]) -> None:
    """Two panels like Coley's slide 4 chart: NYC metro | rest of CT + NY. Each shows PF's change vs. competitors
    for the lower/higher income and fewer/more budget-rival groups, with the gap between each pair in its header."""
    import matplotlib.pyplot as plt
    use_calibri()
    t = table[table["spec"] == CHART_SPEC].set_index(["region", "dimension", "group"])
    x_lo = -13.5
    x_hi = {"dma": 15.5, "rest": 24.0}   # same scale in both panels: widths are proportional to the ranges
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.6), sharey=True, gridspec_kw={
        "wspace": 0.06, "width_ratios": [x_hi[r] - x_lo for r in REGIONS]})
    for ax, reg in zip(axes, REGIONS):
        ticks = [x for x in (-10, -5, 0, 5, 10, 15, 20) if x < x_hi[reg] - 1]
        ax.axvspan(x_lo, 0, color=ZONE, zorder=0, lw=0)
        for y0, y1 in LINE_SEGMENTS:   # vertical lines stop short of the two header rows
            ax.vlines([x for x in ticks if x], y0, y1, color="#E4E4E4", lw=0.8, zorder=0.5)
            ax.vlines(0, y0, y1, color=TEXT, lw=1.2, zorder=1)
        for (dim, grp), y in ROW_Y.items():
            r = t.loc[(reg, dim, grp)]
            key = reg == "dma" and dim == "competition" and grp == "high"
            ax.hlines(y, r["pct_lo"], r["pct_hi"], color=PURPLE if key else LIGHT_PURPLE, lw=4.5 if key else 3.5,
                      capstyle="round", zorder=2)
            ax.scatter([r["pct"]], [y], s=110 if key else 70, color=PURPLE if key else MID_PURPLE, zorder=3,
                       edgecolor="white", linewidth=0.8)
            ax.text(r["pct_hi"] + 0.7, y, signed(r["pct"]), ha="left", va="center", fontsize=12, fontweight="bold",
                    color=PURPLE if key else TEXT)
        for dim, y in HEADER_Y.items():
            gap = t.loc[(reg, dim, "high - low")]
            name = "Income" if dim == "income" else "Budget rivals"
            strong = gap["p"] < 0.05
            ax.text(x_lo + 0.4, y, f"{name}: gap {signed(gap['pct']).replace('%', ' pts')} (p = {gap['p']:.2f})",
                    ha="left", va="center", fontsize=11.5, fontweight="bold", color=PURPLE if strong else GRAY)
        ax.set_xlim(x_lo, x_hi[reg])
        ax.set_ylim(0.15, 4.95)
        ax.set_xticks(ticks)
        ax.set_xticklabels([signed(x).replace(".0", "") if x else "0%" for x in ticks])
        ax.tick_params(length=0, labelsize=11.5)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.set_title(PANEL_TITLES[reg], loc="left", fontsize=12.5, fontweight="bold", pad=4, linespacing=1.1)
    axes[0].set_yticks(list(ROW_Y.values()))
    axes[0].set_yticklabels([ROW_LABELS[k] for k in ROW_Y], fontsize=12)
    axes[0].set_ylabel("Market group (split at the median PF club)", fontsize=11, color=GRAY)
    axes[0].text(x_lo + 0.4, 0.3, "Price hit\nwould show here", color=RED, fontsize=11, va="bottom",
                 linespacing=1.0)
    callout = dict(boxstyle="round,pad=0.3", fc=YELLOW, ec=GOLD, lw=1.1)
    key = t.loc[("dma", "competition", "high")]
    half = (len(crowded_names) + 1) // 2
    names = f"{', '.join(crowded_names[:half])},\n{', '.join(crowded_names[half:])}"
    axes[0].annotate(names, xy=(key["pct"] + 0.8, 1.17), xytext=(1.5, 0.55), fontsize=11, ha="left", va="center", bbox=callout, linespacing=1.05,
                     arrowprops=dict(arrowstyle="-|>", color=TEXT, lw=1.0, shrinkA=0, shrinkB=2))
    axes[1].text(1.0, 0.55, "Already out-growing rivals before $15:\ncompare each pair, not zero", fontsize=11,
                 ha="left", va="center", bbox=callout, linespacing=1.05)
    fig.supxlabel("Change in PF visits vs. competitor gyms after the price rise (%, 95% range)", fontsize=12,
                  y=-0.03)
    fig.savefig(path, dpi=250, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def summary_md(table: pd.DataFrame) -> str:
    def cell(spec, dim, reg, grp):
        x = table[(table["spec"] == spec) & (table["dimension"] == dim) & (table["region"] == reg)
                  & (table["group"] == grp)].iloc[0]
        return f"{x['pct']:+.1f}% ({x['pct_lo']:+.1f} to {x['pct_hi']:+.1f})", x

    lines = ["# Part C: heterogeneity results (slide 6)", "",
             "Change in PF visits vs. competitor gyms after the price increase, % (95% CI). Built by "
             "`partC_markets/src/c3_heterogeneity.py`; full table in `c3_heterogeneity_table.csv`.", ""]
    for spec in SPECS:
        lines += [f"## {spec}", "",
                  "| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |",
                  "|---|---|---|---|---|---|"]
        for dim in DIMENSIONS:
            for reg, name in REGIONS.items():
                lo_txt, lo = cell(spec, dim, reg, "low")
                hi_txt, hi = cell(spec, dim, reg, "high")
                df_txt, df = cell(spec, dim, reg, "high - low")
                lines.append(f"| {dim} | {name} | {lo_txt} | {hi_txt} | {df_txt}, p = {df['p']:.2f} | "
                             f"{lo['n_pf_clubs']:.0f} ({lo['n_markets']:.0f}) / {hi['n_pf_clubs']:.0f} "
                             f"({hi['n_markets']:.0f}) |")
        lines.append("")
    med = table[(table["spec"] == "baseline") & (table["group"] == "low")].drop_duplicates(["dimension", "region"])
    lines += ["## Group cut-offs (median PF club in each region, Nov 2023)", ""]
    for dim, reg, v in med[["dimension", "region", "median_pf_club"]].itertuples(index=False):
        val = f"${v:,.0f}" if dim == "income" else f"{v:,.0f}"
        lines.append(f"- {dim}, {REGIONS[reg]}: higher = above {val}")
    return "\n".join(lines) + "\n"


def main() -> None:
    d = load()
    if DROP_DUPLICATES:
        d = d[~d["club_id"].isin(duplicate_ids())]
        print(f"DROP_DUPLICATES: {len(duplicate_ids())} duplicate clubs dropped from every specification")
    else:
        check_matches_coley(d)
    table = pd.concat([estimate(d, dim, spec) for spec in SPECS for dim in DIMENSIONS], ignore_index=True)
    OUT.mkdir(exist_ok=True)
    cols = ["spec", "dimension", "region", "group", "pct", "pct_lo", "pct_hi", "p", "coef", "se", "n_pf_clubs",
            "n_markets", "median_pf_club", "n_obs", "clusters", "fe", "cluster"]
    table[cols].to_csv(OUT / "c3_heterogeneity_table.csv", index=False, float_format="%.6g")
    (OUT / "c3_summary.md").write_text(summary_md(table))
    print(summary_md(table))
    g, _ = add_groups(d, DIMENSIONS["competition"]["col"])
    crowded = g[(g["pf"] == 1) & (g["region"] == "dma") & g["high"]]
    names = pd.read_parquet(ROOT / "data" / "clean" / "market_county_month.parquet",
                            columns=["county_fips_pr", "county_name"]).drop_duplicates()
    boroughs = {"Bronx County": "Bronx", "Kings County": "Brooklyn", "New York County": "Manhattan",
                "Queens County": "Queens", "Richmond County": "Staten Island"}
    crowded_names = sorted(boroughs.get(n, n) for n in names[names["county_fips_pr"].isin(
        crowded["county_fips_pr"])]["county_name"])
    print(f"NYC area, more budget rivals = {', '.join(crowded_names)} ({crowded['club_id'].nunique()} PF clubs)")
    chart(table, OUT / "c3_heterogeneity.png", crowded_names)
    print("Wrote partC_markets/_out/c3_heterogeneity_table.csv, c3_summary.md, c3_heterogeneity.png")


if __name__ == "__main__":
    main()
