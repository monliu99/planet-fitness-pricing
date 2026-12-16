"""Role A, slide 2 chart: base monthly price by chain, budget vs. premium nest, CT + NY.

Each chain's line is the average base price across its clubs in Coley's visits file (a club counts once, in its
county), so a chain priced differently in CT and NY shows its club-weighted mix. Planet Fitness is split into the
New York DMA (the $14.99 test from Dec 15, 2023) and the rest of CT + NY; the two lines merge at $15 in Jul 2024.

Inputs:  data/clean/prices_chain_month.parquet, data/clean/visits_club_month.parquet
Outputs: partA_prices/_out/a4_price_timeline.png (report), a4_price_timeline_slide.png (larger type, for the pptx)

Uses the class's house chart helpers (nytplot, at the root of Mo's course folder):
uv run --project <esai root> python partA_prices/src/a4_price_timeline.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

import nytplot as nyt

ROOT = Path(__file__).resolve().parents[2]
PRICES = ROOT / "data" / "clean" / "prices_chain_month.parquet"
VISITS = ROOT / "data" / "clean" / "visits_club_month.parquet"
OUT = ROOT / "partA_prices" / "_out" / "a4_price_timeline.png"
OUT_SLIDE = ROOT / "partA_prices" / "_out" / "a4_price_timeline_slide.png"  # larger type, for the pptx

PF = "Planet Fitness"
GRAY = "#c4c4c4"
LABEL_GRAY = "#767676"
WINDOW_END = pd.Timestamp("2026-10-31")
SMALL_PREMIUM = ["Anytime", "Gold's Gym", "LA Fitness", "Snap Fitness"]  # $39-$53, labeled as one group


def chain_lines(prices: pd.DataFrame, visits: pd.DataFrame) -> pd.DataFrame:
    """Club-weighted mean base price per (line, month); PF split into ny_dma vs. the rest."""
    clubs = visits.drop_duplicates("club_id").groupby(["brand", "county_fips"]).size().rename("clubs").reset_index()
    m = prices.merge(clubs, on=["brand", "county_fips"], validate="m:1")
    in_dma = m["county_fips"].isin(prices.loc[prices["price_region"] == "ny_dma", "county_fips"].unique())
    m["line"] = m["brand"]
    m.loc[(m["brand"] == PF) & in_dma, "line"] = "PF DMA"
    m.loc[(m["brand"] == PF) & ~in_dma, "line"] = "PF rest"
    m["wp"] = m["base_price"] * m["clubs"]
    g = m.groupby(["line", "nest", "month"], as_index=False)[["wp", "clubs"]].sum()
    g["price"] = g["wp"] / g["clubs"]
    g["month"] = pd.to_datetime(g["month"])
    # repeat each line's last price at the end of the window so the final month draws as a step, not a point
    end = g.sort_values("month").groupby("line", as_index=False).last().assign(month=WINDOW_END)
    return pd.concat([g, end], ignore_index=True)[["line", "nest", "month", "price"]]


def side_labels(fig, ax, items, fs: float) -> list:
    """Label line ends at the right edge, pushed apart just enough not to overlap.

    items: (text, y, color, n_lines). Works in display units after a draw, then writes point offsets.
    """
    fig.canvas.draw()
    px_per_pt = fig.dpi / 72
    line_px = fs * 1.4 * px_per_pt
    x_end = mdates.date2num(WINDOW_END)
    items = sorted(items, key=lambda it: it[1])
    y0 = [ax.transData.transform((x_end, it[1]))[1] for it in items]
    h = [it[3] * line_px for it in items]
    y = list(y0)
    for _ in range(200):
        moved = False
        for i in range(1, len(y)):
            need = (h[i] + h[i - 1]) / 2 - (y[i] - y[i - 1])
            if need > 0.5:
                y[i] += need / 2
                y[i - 1] -= need / 2
                moved = True
        if not moved:
            break
    # keep the lowest label above the panel's baseline, pushing the others up as needed
    floor = ax.get_window_extent().y0 + h[0] / 2
    y[0] = max(y[0], floor)
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + (h[i] + h[i - 1]) / 2)
    out = []
    for (text, yv, color, _), yl, ys in zip(items, y, y0):
        out += [ax.annotate(text, (x_end, yv), xytext=(5, (yl - ys) / px_per_pt), textcoords="offset points",
                    ha="left", va="center", color=color, fontfamily=nyt.SANS, fontweight="bold", fontsize=fs,
                    annotation_clip=False, linespacing=1.1)]
    return out


def step(ax, d: pd.DataFrame, **kw):
    return ax.plot(d["month"], d["price"], drawstyle="steps-post", **kw)


NOTE = ("Note: Average across each chain's clubs in our sample, before promotions and annual fees. Some prices "
        "require a 12-month contract;\nEquinox is its All Access plan. Budget = \\$25 or less in Jan 2024. New York "
        "area = the New York TV market. Sources: chain websites (Wayback Machine), earnings calls.")
SLIDE_NOTE = ("Note: Average across each chain's clubs in our sample, before promotions and annual fees.\nSome prices "
              "require a 12-month contract; Equinox is its All Access plan. Budget = \\$25 or less in Jan 2024.")


def draw(by: dict, out: Path, figsize: tuple, fs: float, note: str, july_label: bool = True) -> None:
    """fs = label font size; the report version uses 9.5, the slide version is drawn larger to read on a projector."""
    k = fs / 9.5
    nyt.use()
    plt.rcParams["font.size"] = 10.5 * k
    fig, (top, bot) = plt.subplots(2, 1, sharex=True, figsize=figsize, height_ratios=[1.15, 1])
    lab = dict(fontfamily=nyt.SANS, fontweight="bold", fontsize=fs)

    # Budget panel: PF in color, rivals in gray
    budget_rivals = ["Retro Fitness", "Blink", "Crunch", "Edge Fitness"]
    for name in budget_rivals:
        step(top, by[name], color=GRAY, lw=1.4, zorder=2)
    dma, rest = by["PF DMA"], by["PF rest"]
    jan, jul = pd.Timestamp("2024-01-01"), pd.Timestamp("2024-07-01")
    p_test = float(dma.loc[dma["month"] == jan, "price"].iloc[0])
    nyt.highlight(top, dma["month"], dma["price"], jan, jul, nyt.CORAL)
    step(top, rest, color=nyt.SAGE.line, lw=2.4, zorder=3)
    top.plot([jan, jan, jul], [10, p_test, p_test], color=nyt.CORAL.line, lw=2.4, zorder=4)  # the test only
    if july_label:
        top.annotate("\\$15 from July 2024", (jul, 15), xytext=(6, -6), textcoords="offset points",
                     ha="left", va="top", color=nyt.SAGE.line, **lab)
    top.annotate("New York-area test, \\$14.99", (jan, p_test), xytext=(0, 8), textcoords="offset points",
                 ha="left", va="bottom", color=nyt.CORAL.line, **lab)
    top.annotate("Planet Fitness, \\$10", (pd.Timestamp("2023-01-01"), 10), xytext=(4, -6),
                 textcoords="offset points", ha="left", va="top", color=nyt.SAGE.line, **lab)
    top.set_ylim(0, 30)
    nyt.format_y(top, prefix="$", step=10)
    nyt.panel_title(top, "Budget gyms", fontsize=12 * k)
    budget_labels = [(n, by[n]["price"].iloc[-1], LABEL_GRAY, 1) for n in budget_rivals]
    budget_labels.append(("Planet Fitness" if july_label else "Planet Fitness, \\$15", rest["price"].iloc[-1],
                          nyt.SAGE.line, 1))

    # Premium panel: all gray, the four similar low-priced chains labeled as one group
    premium = ["Equinox", "Life Time", "Orangetheory", "NYSC"]
    for name in premium + SMALL_PREMIUM:
        step(bot, by[name], color=GRAY, lw=1.4, zorder=2)
    small_mid = sum(by[n]["price"].iloc[-1] for n in SMALL_PREMIUM) / len(SMALL_PREMIUM)
    premium_labels = [(n, by[n]["price"].iloc[-1], LABEL_GRAY, 1) for n in premium]
    premium_labels.append(("Anytime, Gold's,\nLA Fitness, Snap", small_mid, LABEL_GRAY, 2))
    bot.set_ylim(0, 400)
    nyt.format_y(bot, prefix="$", step=100)
    nyt.panel_title(bot, "Premium gyms", fontsize=12 * k)

    bot.xaxis.set_major_locator(mdates.YearLocator())
    bot.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    bot.set_xlim(pd.Timestamp("2023-01-01"), WINDOW_END)
    for ax in (top, bot):
        ax.margins(x=0)

    # place, let constrained layout settle around the labels, then place again on the settled axes
    for final in (False, True):
        made = side_labels(fig, top, budget_labels, fs) + side_labels(fig, bot, premium_labels, fs)
        if not final:
            fig.canvas.draw()
            for a in made:
                a.remove()
    nyt.title(fig, "Advertised monthly price for a new member, by gym chain, CT + NY", fontsize=14 * min(k, 1.1))
    nyt.note(fig, note, fontsize=9 * min(k, 1.15))
    out.parent.mkdir(parents=True, exist_ok=True)
    nyt.save(fig, out)
    plt.close(fig)
    print(f"wrote {out.relative_to(ROOT)}")


def main() -> None:
    lines = chain_lines(pd.read_parquet(PRICES), pd.read_parquet(VISITS, columns=["club_id", "brand", "county_fips"]))
    by = {k: g.sort_values("month") for k, g in lines.groupby("line")}
    draw(by, OUT, (9, 6.6), 9.5, NOTE)
    draw(by, OUT_SLIDE, (7.7, 5.25), 12, SLIDE_NOTE, july_label=False)  # the slide text gives the date


if __name__ == "__main__":
    main()
