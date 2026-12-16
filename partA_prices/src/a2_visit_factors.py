"""Role A: visits-to-members factors, calibrated so both nests are on Advan's visit scale.

members (club, month) = Advan visits / visits_per_member[nest]

- Budget nest: calibrated on Planet Fitness; premium nest: calibrated on Life Time (both public, both report
  members/memberships and clubs). Using Life Time's self-reported 13 visits a month would mix true visits with
  Advan's sampled visits, which are far lower, and overstate premium shares relative to budget.
- visits_per_member (year) = median Advan visits per club-month (CT + NY, full months, Jun-Aug dropped because of
  PF's free High School Summer Pass; dropped for both chains to keep them symmetric)
  / members per club (filings; average of the prior and current period-end ratios, current only if prior missing).
- Recommended: the yearly factor for the observation's nest and year (row == "year"). Advan's visits per club rise
  every year while members per club are flat, so a single pooled factor would turn Advan panel growth into fake
  member growth; the yearly factor re-anchors each year to the filings. 2026 covers Jan-May and Sep (Q4 not out;
  Jun-Aug dropped). Alternatives: row == "pooled" (mean of the yearly factors) and x0.5 / x2 of it.

Inputs:  data/clean/visits_club_month.parquet (Coley, Role B), partA_prices/aux/chain_counts.csv
Outputs: data/clean/visits_to_members.csv, data/clean/chain_counts.csv, partA_prices/_out/a2_factor_summary.md

Run from the repo root: python partA_prices/src/a2_visit_factors.py [--visits PATH]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
VISITS = ROOT / "data" / "clean" / "visits_club_month.parquet"
COUNTS = ROOT / "partA_prices" / "aux" / "chain_counts.csv"
OUT = ROOT / "data" / "clean" / "visits_to_members.csv"
COUNTS_OUT = ROOT / "data" / "clean" / "chain_counts.csv"
SUMMARY = ROOT / "partA_prices" / "_out" / "a2_factor_summary.md"

CALIBRATE = {"budget": "Planet Fitness", "premium": "Life Time"}
SUMMER = (6, 7, 8)
LT_BENCHMARK = {  # Life Time-reported visits, NOT on Advan's scale; for comparison only
    "visits_per_member": 135 / 12, "year": 2023,
    "source": "https://www.sec.gov/Archives/edgar/data/1869198/000186919824000005/lth-20231231xex991.htm",
    "note": "Life Time-reported 135 average visits per membership in 2023 (11.25/month); true visits, not Advan scale",
}


def members_per_club(counts: pd.DataFrame) -> pd.DataFrame:
    c = counts.dropna(subset=["members", "clubs"]).copy()
    c["year"] = pd.to_datetime(c["period_end"]).dt.year
    c["ratio"] = c["members"] / c["clubs"]
    c = c.sort_values("period_end").groupby(["brand", "year"], as_index=False).last()
    rows = []
    for brand, g in c.groupby("brand"):
        g = g.set_index("year")["ratio"]
        for year, ratio in g.items():
            prev = g.get(year - 1)
            rows.append({"brand": brand, "year": year,
                         "members_per_club": ratio if prev is None else (prev + ratio) / 2})
    return pd.DataFrame(rows)


def yearly_factors(visits: pd.DataFrame, counts: pd.DataFrame) -> pd.DataFrame:
    v = visits[visits["brand"].isin(CALIBRATE.values()) & visits["full_month"]].copy()
    month = pd.to_datetime(v["month"])
    v = v[~month.dt.month.isin(SUMMER)]
    v["year"] = pd.to_datetime(v["month"]).dt.year
    adv = (v.groupby(["brand", "year"])
           .agg(advan_median_visits=("visits", "median"), n_club_months=("visits", "size"),
                n_clubs=("club_id", "nunique"))
           .reset_index())
    f = adv.merge(members_per_club(counts), on=["brand", "year"], how="inner", validate="1:1")
    f["visits_per_member"] = f["advan_median_visits"] / f["members_per_club"]
    f["nest"] = f["brand"].map({b: n for n, b in CALIBRATE.items()})
    return f


def factor_table(yearly: pd.DataFrame) -> pd.DataFrame:
    out = [yearly.assign(row="year", calibrated_on=yearly["brand"], note="", source="")]
    for nest, g in yearly.groupby("nest"):
        rec = g["visits_per_member"].mean()
        base = {"nest": nest, "calibrated_on": CALIBRATE[nest], "year": None, "source": ""}
        cv = g["visits_per_member"].std() / rec if len(g) > 1 else 0.0
        out.append(pd.DataFrame([
            {**base, "row": "pooled", "visits_per_member": rec,
             "note": f"alternative: mean of {len(g)} yearly factors (coefficient of variation {cv:.2f})"},
            {**base, "row": "sensitivity_x0.5", "visits_per_member": rec * 0.5, "note": "half the pooled factor"},
            {**base, "row": "sensitivity_x2", "visits_per_member": rec * 2, "note": "double the pooled factor"},
        ]))
    t = pd.concat(out, ignore_index=True)
    t.loc[t["row"] == "year", "note"] = "recommended: use the factor for the observation's nest and year"
    cols = ["row", "nest", "calibrated_on", "year", "visits_per_member", "advan_median_visits",
            "members_per_club", "n_club_months", "n_clubs", "note", "source"]
    return t[cols]


def with_benchmark(t: pd.DataFrame) -> pd.DataFrame:
    b = {"row": "benchmark_not_advan_scale", "nest": "premium", "calibrated_on": "Life Time", **LT_BENCHMARK}
    return pd.concat([t, pd.DataFrame([b])], ignore_index=True)[t.columns]


def summary(t: pd.DataFrame) -> str:
    y = t[t.row == "year"]
    rec = t[t.row == "pooled"].set_index("nest")
    lines = ["# Visits-to-members factors", "",
             "`members = Advan visits / visits_per_member[nest, year]`. Calibrated on Planet Fitness (budget) and Life Time "
             "(premium): median Advan visits per club-month in CT + NY (full months, Jun-Aug dropped) divided by "
             "members per club from filings.", "",
             "| Nest | Year | Advan median visits | Members per club | Visits per member | Club-months |",
             "|---|---|---|---|---|---|"]
    for r in y.sort_values(["nest", "year"]).itertuples():
        lines.append(f"| {r.nest} | {int(r.year)} | {r.advan_median_visits:,.0f} | {r.members_per_club:,.0f} | "
                     f"{r.visits_per_member:.3f} | {int(r.n_club_months)} |")
    lines += ["", "**Recommended: the yearly factor** for each observation's nest and year. Advan's visits per club "
              "rise every year while filed members per club are flat, so one pooled factor would show Advan panel "
              "growth as member growth. 2026 uses Jan-May and Sep only.", "",
              "Pooled alternative: " + "; ".join(f"{n} {rec.loc[n, 'visits_per_member']:.3f} ({rec.loc[n, 'note']})"
                                                for n in rec.index),
              "", "Sensitivity rows (x0.5, x2 of the pooled factor) are in the CSV. A single factor per nest cancels out of within-nest "
              "shares and is absorbed by brand fixed effects; it moves only the outside-option share and elasticity "
              "levels.", "",
              f"For comparison, Life Time reports {LT_BENCHMARK['visits_per_member']:.2f} true visits per membership "
              "per month (2023). Advan records far fewer visits per member, so that number must not be used with Advan "
              "visits."]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--visits", type=Path, default=VISITS)
    args = ap.parse_args()
    visits = pd.read_parquet(args.visits, columns=["club_id", "brand", "month", "visits", "full_month"])
    counts = pd.read_csv(COUNTS)
    t = with_benchmark(factor_table(yearly_factors(visits, counts)))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(OUT, index=False)
    counts.to_csv(COUNTS_OUT, index=False)
    SUMMARY.write_text(summary(t), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}, {COUNTS_OUT.relative_to(ROOT)}, {SUMMARY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
