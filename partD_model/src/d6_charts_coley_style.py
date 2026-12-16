"""Part D charts in Coley's slide style (purple bars, yellow callouts, Calibri), for D_slides_7_8_coley_style.pptx.

1. d6_price_effect.png: PF's member change from $10 -> $15 implied by each specification, with 95% ranges.
2. d6_diversion.png: where PF's lost members go, nested vs. plain logit.

Inputs: data/clean/estimation_panel.parquet, partD_model/_out/d3_estimates.csv, d4_diversion.csv
Run from the repo root: uv run --project partD_model partD_model/src/d6_charts_coley_style.py
"""

from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "partD_model" / "_out"

PURPLE, LIGHT_PURPLE, LAVENDER = "#5B2A86", "#C3B1D9", "#F3EEF8"
RED, ZONE = "#C0392B", "#F9EDED"
YELLOW, GOLD, TEXT, GRID = "#FFF1C2", "#E0A800", "#1B1B1A", "#DDDDDD"

for f in ("calibri.ttf", "calibrib.ttf"):
    path = Path("C:/Windows/Fonts") / f
    if path.exists():
        font_manager.fontManager.addfont(str(path))
plt.rcParams.update({"font.family": ["Calibri", "DejaVu Sans"], "font.size": 13, "text.color": TEXT,
                     "axes.edgecolor": "#888888", "axes.labelcolor": TEXT, "xtick.color": TEXT, "ytick.color": TEXT})

CALLOUT = dict(boxstyle="round,pad=0.35", fc=YELLOW, ec=GOLD, lw=1.2)
ARROW = dict(arrowstyle="-|>", color=TEXT, lw=1.1, shrinkA=0, shrinkB=3)

# Specifications shown, in plain language (column ids from d3_estimates.csv)
SPECS = [
    ("2", "Brand + month controls\n(plain logit)"),
    ("4", "Nested logit, 2SLS\n(main model)"),
    ("6", "+ county × month\ncontrols"),
    ("8", "PF's timing only\n(like the event study)"),
    ("9", "PF's timing + county\n× month controls"),
]


def pf_shares() -> tuple[float, float]:
    """PF's member-weighted share of adults and of the budget nest, Oct 2025 - Sep 2026."""
    p = pd.read_parquet(ROOT / "data" / "clean" / "estimation_panel.parquet")
    pf = p[(p.brand == "Planet Fitness") & (p.month >= date(2025, 10, 1))]
    w = pf["members"] / pf["members"].sum()
    return float((pf["share"] * w).sum()), float((pf["within_nest_share"] * w).sum())


def price_effect_chart() -> None:
    est = pd.read_csv(OUT / "d3_estimates.csv", dtype={"col": str}).set_index("col")
    s_j, s_jg = pf_shares()
    rows = []
    for col, label in SPECS:
        r = est.loc[col]
        # Same conversion as d4 for every column: alpha from that column, shares and sigma from the main model
        sigma = est.loc["4", "sigma"]
        D = 1 / (1 - sigma) - sigma / (1 - sigma) * s_jg - s_j
        pct = lambda a: (np.exp(-a * 5 * D) - 1) * 100  # % change in PF members, $10 -> $15
        rows.append((label, pct(r["alpha"]), pct(r["alpha"] + 1.96 * r["alpha_se"]),
                     pct(r["alpha"] - 1.96 * r["alpha_se"])))
    d = pd.DataFrame(rows, columns=["label", "pct", "lo", "hi"])
    d.to_csv(OUT / "d6_price_effect.csv", index=False)

    fig, ax = plt.subplots(figsize=(7.5, 3.75), dpi=300)
    y = np.arange(len(d))[::-1]
    lo_lim = min(d.lo.min(), -5) - 1.5
    ax.axvspan(lo_lim, 0, color=ZONE, zorder=0)
    ax.text(lo_lim + 0.25, y.min() - 0.5, "Price hit\nwould show here", color=RED, fontsize=12, va="center")
    ax.axvline(0, color=TEXT, lw=1)
    for yi, r in zip(y, d.itertuples()):
        main = r.label.startswith("PF's timing only")
        c = PURPLE if main else LIGHT_PURPLE
        ax.plot([r.lo, r.hi], [yi, yi], color=c, lw=4 if main else 3, solid_capstyle="round", zorder=2)
        ax.plot(r.pct, yi, "o", color=PURPLE if main else "#9C83BD", ms=9 if main else 7, zorder=3)
    ax.set_yticks(y, d.label, fontsize=12)
    ax.set_xlim(lo_lim, max(d.hi.max(), 4) + 1.5)
    ax.set_ylim(y.min() - 0.9, y.max() + 0.6)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%".replace("-", "−") if v else "0%")
    ax.set_xlabel(r"Change in PF members from \$10 → \$15 (95% range)", fontsize=12)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)

    simple = d.iloc[0]
    ax.annotate("Wrong sign = price endogeneity:\nchains raised prices while\ntheir demand was growing",
                xy=(simple.pct, y[0]), xytext=(simple.hi + 0.6, y[0] - 0.55), fontsize=11.5,
                bbox=CALLOUT, arrowprops=ARROW, va="center")
    main = d.iloc[3]
    ax.annotate(f"≈ 0; at most {main.lo:.1f}%".replace("-", "−"), xy=(main.lo, y[3]), xytext=(lo_lim + 0.4, y[3] + 0.55),
                fontsize=11.5, bbox=CALLOUT, arrowprops=ARROW, va="center")
    fig.tight_layout()
    fig.savefig(OUT / "d6_price_effect.png")
    plt.close(fig)


def diversion_chart() -> None:
    t = pd.read_csv(OUT / "d4_diversion.csv", index_col=0)
    logit, nested = t.iloc[:, 0] * 100, t.iloc[:, 1] * 100
    order = ["No chain gym", "Other budget chains", "Premium chains"]
    labels = ["No chain gym\n(no gym or independent)", "Other budget chains\n(Crunch, Blink, Edge, Retro)",
              "Premium chains\n(LA Fitness, Equinox, …)"]
    fig, ax = plt.subplots(figsize=(7.6, 4.6), dpi=300)
    y = np.arange(len(order))[::-1]  # first category at the top
    h = 0.36
    ax.barh(y + h / 2, nested[order], h, color=PURPLE, label="Nested logit (σ = 0.30)")
    ax.barh(y - h / 2, logit[order], h, color=LIGHT_PURPLE, label="Plain logit (σ = 0)")
    for yi, dest in zip(y, order):
        ax.text(nested[dest] + 1.2, yi + h / 2, f"{nested[dest]:.0f}%", va="center", fontsize=13, weight="bold",
                color=PURPLE)
        ax.text(logit[dest] + 1.2, yi - h / 2, f"{logit[dest]:.0f}%", va="center", fontsize=13, color="#7D6A99")
    ax.set_yticks(y, labels, fontsize=12)
    ax.set_xlim(0, 92)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax.set_xlabel("Share of the members PF loses to a price increase", fontsize=12)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, loc="lower right", fontsize=12)
    budget_y = y[order.index("Other budget chains")]
    ax.annotate("Budget rivals get 18%,\nnot the 7% a plain logit says",
                xy=(nested["Other budget chains"] + 6.5, budget_y + h / 2), xytext=(55, budget_y + 0.05),
                fontsize=11.5, bbox=CALLOUT, arrowprops=ARROW, ha="center", va="center")
    fig.tight_layout()
    fig.savefig(OUT / "d6_diversion.png")
    plt.close(fig)


if __name__ == "__main__":
    price_effect_chart()
    diversion_chart()
    print(pd.read_csv(OUT / "d6_price_effect.csv").round(2).to_string(index=False))
