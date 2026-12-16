"""Role A: expand sourced price spells into the brand x county x month price file for the demand model.

Inputs
- partA_prices/aux/price_events.csv: one row per price spell (brand, state, optional region, series, dates, source).
- partA_prices/aux/brand_counties.csv: the brand x county pairs in Coley's visits file (brand, state, county_fips).
- partA_prices/aux/regions.csv: county lists for sub-state price regions (ny_dma = Nielsen's New York DMA, which
  includes Fairfield County, CT; Planet Fitness tested $14.99 there from Dec 2023).
Outputs
- data/clean/prices_chain_month.parquet: one row per brand x county x month, Jan 2023 - Oct 2026.
- partA_prices/_out/a1_price_summary.md

Rules
- `state`: CT, NY, or both. `region`: blank (whole state) or a region name; a region spell overrides the
  statewide spell for counties in that region while it is in effect.
- `series`: base (defines base_price; must cover every month of every brand-county pair), upper (top tier,
  optional), promo (limited-time new-member offer, optional), reference (kept in the CSV only).
- base and upper: a month takes the price in effect on its 1st, so a change shows from the first full month at
  the new price (PF's $15 Classic started June 28, 2024: June = $10, July = $15; PF's NY DMA $14.99 started
  Dec 15, 2023: Dec = $10, Jan = $14.99). Same event timing as Part B's event study. promo: shown in any month it runs at least one day, with `promo_days`.
- nest = budget if the brand's mean Jan 2024 base price <= $25/month, else premium (project_plan.md section 2);
  fixed per brand so no brand switches nest mid-panel.

Run from the repo root: python partA_prices/src/a1_build_prices.py
"""
from __future__ import annotations

import calendar
import datetime as dt
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
AUX = ROOT / "partA_prices" / "aux"
EVENTS = AUX / "price_events.csv"
BRAND_COUNTIES = AUX / "brand_counties.csv"
REGIONS = AUX / "regions.csv"
OUT = ROOT / "data" / "clean" / "prices_chain_month.parquet"
SUMMARY = ROOT / "partA_prices" / "_out" / "a1_price_summary.md"

FIRST_MONTH, LAST_MONTH = dt.date(2023, 1, 1), dt.date(2026, 10, 1)
WINDOW_END = dt.date(2026, 10, 31)
BUDGET_CUTOFF = 25.0
NEST_MONTH = dt.date(2024, 1, 1)
SERIES = {"base", "upper", "promo", "reference"}


def months() -> list[dt.date]:
    return [d.date() for d in pd.date_range(FIRST_MONTH, LAST_MONTH, freq="MS")]


def _blank(s: pd.Series) -> pd.Series:
    return s.isna() | (s.astype(str).str.strip() == "")


def load_regions(path: Path = REGIONS) -> dict[str, set[str]]:
    r = pd.read_csv(path, dtype=str)
    return {name: set(g["county_fips"]) for name, g in r.groupby("region")}


def _spells(events: pd.DataFrame, regions: dict[str, set[str]]) -> pd.DataFrame:
    ev = events.copy()
    for col, default in (("state", "both"), ("region", "")):
        if col not in ev:
            ev[col] = default
    ev["region"] = ev["region"].fillna("").astype(str).str.strip()
    bad = set(ev["series"]) - SERIES
    if bad:
        raise ValueError(f"unknown series {sorted(bad)}; use {sorted(SERIES)}")
    bad = set(ev["state"]) - {"CT", "NY", "both"}
    if bad:
        raise ValueError(f"unknown state {sorted(bad)}; use CT, NY or both")
    ev = ev[ev["series"] != "reference"].copy()
    bad = set(ev["region"]) - set(regions) - {""}
    if bad:
        raise ValueError(f"unknown region {sorted(bad)}; defined: {sorted(regions)}")
    if _blank(ev["valid_from"]).any():
        raise ValueError("every spell needs valid_from:\n" + ev.loc[_blank(ev["valid_from"])].to_string())
    ev["start"] = pd.to_datetime(ev["valid_from"]).dt.date
    end = pd.to_datetime(ev["valid_to"].where(~_blank(ev["valid_to"]))).dt.date
    ev["end"] = end.where(end.notna(), WINDOW_END)
    if (ev["end"] < ev["start"]).any():
        raise ValueError("valid_to before valid_from:\n" + ev.loc[ev["end"] < ev["start"]].to_string())
    both = ev[ev["state"] == "both"]
    return pd.concat([ev[ev["state"] != "both"], both.assign(state="CT"), both.assign(state="NY")],
                     ignore_index=True)


def _check_no_overlap(spells: pd.DataFrame) -> None:
    for key, g in spells.groupby(["brand", "state", "region", "series"]):
        g = g.sort_values("start")
        if (g["start"] <= g["end"].shift()).any():
            raise ValueError(f"spells overlap for {key}:\n{g[['tier', 'base_price', 'start', 'end']]}")


class _Lookup:
    """Spells grouped by (brand, state, series) for fast lookup; region spells beat statewide spells."""

    def __init__(self, spells: pd.DataFrame, regions: dict[str, set[str]]):
        self.regions = regions
        self.by_key: dict[tuple, list[dict]] = defaultdict(list)
        for rec in spells.to_dict("records"):
            self.by_key[(rec["brand"], rec["state"], rec["series"])].append(rec)

    def _applies(self, rec: dict, county: str) -> bool:
        return rec["region"] == "" or county in self.regions[rec["region"]]

    def on(self, brand: str, state: str, county: str, series: str, day: dt.date) -> dict | None:
        hits = [r for r in self.by_key[(brand, state, series)]
                if r["start"] <= day <= r["end"] and self._applies(r, county)]
        regional = [r for r in hits if r["region"]]
        return (regional or hits or [None])[0]

    def promo(self, brand: str, state: str, county: str, month: dt.date) -> tuple[dict | None, int]:
        last = month.replace(day=calendar.monthrange(month.year, month.month)[1])
        hits = [r for r in self.by_key[(brand, state, "promo")]
                if r["start"] <= last and r["end"] >= month and self._applies(r, county)]
        hits = [r for r in hits if r["region"]] or hits
        if not hits:
            return None, 0
        r = hits[0]
        return r, (min(r["end"], last) - max(r["start"], month)).days + 1


def build(events: pd.DataFrame, brand_counties: pd.DataFrame,
          regions: dict[str, set[str]] | None = None) -> pd.DataFrame:
    regions = regions or {}
    spells = _spells(events, regions)
    _check_no_overlap(spells)
    pairs = brand_counties[["brand", "state", "county_fips"]].drop_duplicates()
    base = spells[spells["series"] == "base"]
    missing = sorted({f"{b} {s}" for b, s in zip(pairs["brand"], pairs["state"])
                      if not ((base["brand"] == b) & (base["state"] == s)).any()})
    if missing:
        raise ValueError(f"no base price spells for: {', '.join(missing)}")

    look = _Lookup(spells, regions)
    rows = []
    for brand, state, county in pairs.itertuples(index=False):
        for month in months():
            day = month.replace(day=1)
            b = look.on(brand, state, county, "base", day)
            if b is None:
                raise ValueError(f"no base price for {brand} {state} {county} in {month:%Y-%m}")
            up = look.on(brand, state, county, "upper", day)
            pr, promo_days = look.promo(brand, state, county, month)
            rows.append({
                "brand": brand, "state": state, "county_fips": county, "month": month,
                "base_price": float(b["base_price"]),
                "source": b["source_url"],
                "price_region": b["region"] or "statewide",
                "tier": b["tier"],
                "annual_fee": pd.to_numeric(b.get("annual_fee"), errors="coerce"),
                "upper_tier": None if up is None else up["tier"],
                "upper_price": float("nan") if up is None else float(up["base_price"]),
                "promo_price": float("nan") if pr is None else float(pr["base_price"]),
                "promo_days": promo_days,
                "confidence": b["confidence"],
                "price_note": b["note"] if isinstance(b["note"], str) else "",
            })
    df = pd.DataFrame(rows)
    ref = df[df["month"] == NEST_MONTH].groupby("brand")["base_price"].mean()
    nest = (ref <= BUDGET_CUTOFF).map({True: "budget", False: "premium"})
    df.insert(4, "nest", df["brand"].map(nest))
    return df


def summary(df: pd.DataFrame) -> str:
    g0 = df.groupby(["brand", "state", "price_region", "month"], as_index=False).agg(
        base_price=("base_price", "first"), tier=("tier", "first"), nest=("nest", "first"),
        upper_tier=("upper_tier", "first"), upper_price=("upper_price", "first"), confidence=("confidence", "first"),
        n_counties=("county_fips", "nunique"))
    lines = ["# Price file summary", "",
             f"{df.brand.nunique()} brands, {len(df.groupby(['brand', 'county_fips']))} brand-county pairs x "
             f"{df.month.nunique()} months ({df.month.min():%b %Y} - {df.month.max():%b %Y}). "
             f"Budget = mean Jan 2024 base price <= ${BUDGET_CUTOFF:.0f}, fixed per brand. A price change shows from "
             "the first full month at the new price (the price on the 1st; same timing as Part B). Rows below are by state; "
             "`ny_dma` marks months when a New York DMA price overrode the statewide price.", "",
             "| Brand | State | Nest | Base tier | Base price path (statewide unless marked) | Upper tier (latest) | Confidence |",
             "|---|---|---|---|---|---|---|"]
    for (brand, state), g in g0.sort_values(["nest", "brand", "state", "month"]).groupby(["brand", "state"], sort=False):
        paths = []
        for region, gr in g.groupby("price_region"):
            gr = gr.sort_values("month")
            mi = pd.Series([m.year * 12 + m.month for m in gr.month], index=gr.index)
            ch = gr[(gr.base_price != gr.base_price.shift()) | (mi.diff() != 1)]
            tag = "" if region == "statewide" else f"[{region}] "
            paths.append(tag + " → ".join(f"${p:,.2f} ({m:%b %Y})" for m, p in zip(ch.month, ch.base_price)))
        last = df[(df.brand == brand) & (df.state == state) & (df.month == df.month.max())].dropna(subset=["upper_price"])
        upper = "" if last.empty else f"{last.upper_tier.iloc[0]} " + " / ".join(
            f"${p:,.2f}" for p in sorted(last.upper_price.unique()))
        conf = "/".join(dict.fromkeys(g.confidence))
        lines.append(f"| {brand} | {state} | {g.nest.iloc[0]} | {g.sort_values('month').tier.iloc[-1]} | "
                     f"{'; '.join(paths)} | {upper} | {conf} |")
    promo = df[df.promo_days > 0]
    if not promo.empty:
        lines += ["", "Promotions (`promo_price`, `promo_days`; `base_price` unchanged): " + "; ".join(
            f"{b} ${p:.2f} in {', '.join(f'{m:%b %Y} ({d} days)' for m, d in g[['month', 'promo_days']].drop_duplicates().itertuples(index=False))}"
            for (b, p), g in promo.groupby(["brand", "promo_price"]))]
    return "\n".join(lines) + "\n"


def main() -> None:
    events = pd.read_csv(EVENTS, dtype={"valid_from": str, "valid_to": str, "region": str})
    bc = pd.read_csv(BRAND_COUNTIES, dtype={"county_fips": str})
    df = build(events, bc, load_regions())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT, index=False)
    SUMMARY.write_text(summary(df), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({len(df)} rows) and {SUMMARY.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
