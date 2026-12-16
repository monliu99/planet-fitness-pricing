"""Part C, step 2: market file and gym counts for Holly's merge (market = county x month).

Market = county by `county_fips_pr`: CT's 9 planning regions and NY's 62 counties, the geography of 2022+ ACS.
Every shared data file already carries `county_fips_pr` for each club, so no spatial join is needed.
Months: the 44 full months in Coley's visits file (Feb 2023 - Sep 2026).

Inputs
  data/clean/fitness_pois_ct_ny.parquet      (B) every CT/NY gym, chains + independents, first/last week seen
  data/clean/visits_club_month.parquet       (B) month list; cross-check of chain-club counts
  data/clean/prices_chain_month.parquet      (A) nest per brand
  partC_markets/aux/acs_county_year.parquet  (c1) adult population and median household income

Outputs
  data/clean/market_county_month.parquet     county_fips_pr x month: ACS + gym counts
  data/clean/gym_counts_brand_month.parquet  county_fips_pr x month x brand: open clubs (for rival counts)
  partC_markets/_out/c2_market_summary.md

Run from the repo root:  uv run --project partC_markets partC_markets/src/c2_build_markets.py
"""

import datetime as dt
from pathlib import Path

import polars as pl

# ---- Team choices: change one here, rerun, and both output files update -------------------------------------
NEST_OVERRIDES: dict[str, str] = {}  # move a brand between nests, e.g. {"Crunch": "premium"}.
                                     # Default nests come from Mo's price file.
NON_MODEL_BRANDS: list[str] = []     # brands to count as "other" gyms instead of as chains, e.g. the 5 chains
                                     # outside the plan: ["Retro Fitness", "NYSC", "Edge Fitness",
                                     # "Snap Fitness", "Gold's Gym"]
GYM_NAICS: tuple[str, ...] = ("713940", "611620")  # 713940 fitness centers; 611620 sports instruction (16 POIs)
FIXED_ACS_YEAR: int | None = None    # None: each month uses the newest ACS 5-year vintage up to its year
                                     # (2023 -> 2019-23, 2024+ -> 2020-24). Set e.g. 2024 for one vintage.
# --------------------------------------------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]
PART = ROOT / "partC_markets"
CLEAN = ROOT / "data" / "clean"
OTHER = "Other"  # Coley's label for gyms that are not one of the 13 chains (independents, unnamed POIs)


def month_end(col: str = "month") -> pl.Expr:
    return pl.col(col).dt.month_end()


def nest_by_brand(prices: pl.DataFrame, overrides: dict[str, str]) -> pl.DataFrame:
    """One nest per brand from the price file, then the team's overrides."""
    nests = prices.select("brand", "nest").unique()
    dup = nests.group_by("brand").len().filter(pl.col("len") > 1)
    assert dup.is_empty(), f"Brands with more than one nest in the price file: {dup['brand'].to_list()}"
    unknown = set(overrides) - set(nests["brand"])
    assert not unknown, f"NEST_OVERRIDES names brands not in the price file: {sorted(unknown)}"
    bad = {b: n for b, n in overrides.items() if n not in ("budget", "premium")}
    assert not bad, f"NEST_OVERRIDES must be 'budget' or 'premium': {bad}"
    return nests.with_columns(
        nest=pl.col("brand").replace_strict(overrides, default=pl.col("nest"), return_dtype=pl.String)
    )


def label_gyms(pois: pl.DataFrame, nests: pl.DataFrame, non_model: list[str], naics: tuple[str, ...]) -> pl.DataFrame:
    """Gyms with a market, a modeled brand (or Other) and a nest (null for Other)."""
    unknown = set(non_model) - set(nests["brand"])
    assert not unknown, f"NON_MODEL_BRANDS names brands not in the price file: {sorted(unknown)}"
    gyms = (
        # Coley's notes: 8 POIs have a missing or out-of-state county; drop them.
        pois.filter(pl.col("naics_code").is_in(naics), pl.col("county_fips_pr").str.slice(0, 2).is_in(["09", "36"]))
        .with_columns(brand=pl.when(pl.col("brand").is_in(non_model)).then(pl.lit(OTHER)).otherwise("brand"))
        .join(nests, on="brand", how="left", validate="m:1")
    )
    no_nest = gyms.filter(pl.col("brand") != OTHER, pl.col("nest").is_null())["brand"].unique().to_list()
    assert not no_nest, f"Chains with no nest in the price file: {no_nest}"
    return gyms.select("club_id", "brand", "nest", "county_fips_pr", "nyc_dma", "first_week", "last_week")


def open_by_month(gyms: pl.DataFrame, months: pl.Series) -> pl.DataFrame:
    """One row per gym x month it was open: Advan saw visits in a week starting inside or before the month and
    again in a week starting inside or after it (first_week <= month end and last_week >= month start)."""
    return (
        gyms.join(pl.DataFrame({"month": months}), how="cross")
        .filter(pl.col("first_week") <= month_end(), pl.col("last_week") >= pl.col("month"))
    )


def brand_counts(open_gyms: pl.DataFrame) -> pl.DataFrame:
    """county_fips_pr x month x brand: open clubs of each modeled chain (Other excluded)."""
    return (
        open_gyms.filter(pl.col("brand") != OTHER)
        .group_by("county_fips_pr", "month", "brand", "nest")
        .agg(n_clubs=pl.len().cast(pl.Int64))
        .sort("county_fips_pr", "month", "brand")
    )


def market_counts(open_gyms: pl.DataFrame) -> pl.DataFrame:
    is_chain = pl.col("brand") != OTHER
    return open_gyms.group_by("county_fips_pr", "month").agg(
        n_pf_clubs=(pl.col("brand") == "Planet Fitness").sum(),
        n_budget_clubs=(pl.col("nest") == "budget").sum(),
        n_premium_clubs=(pl.col("nest") == "premium").sum(),
        n_chain_clubs=is_chain.sum(),
        n_other_gyms=(~is_chain).sum(),
        n_all_gyms=pl.len(),
    )


def acs_for_month(months: pl.DataFrame, acs_years: list[int], fixed: int | None) -> pl.DataFrame:
    """Which ACS 5-year vintage each month uses."""
    if fixed is not None:
        assert fixed in acs_years, f"FIXED_ACS_YEAR={fixed} not downloaded; have {acs_years}"
        return months.with_columns(acs_year=pl.lit(fixed, dtype=pl.Int32))
    return months.with_columns(
        acs_year=pl.min_horizontal(pl.col("month").dt.year(), pl.lit(max(acs_years))).cast(pl.Int32)
    )


def build_market(acs: pl.DataFrame, counts: pl.DataFrame, gyms: pl.DataFrame, months: pl.Series,
                 fixed_acs_year: int | None) -> pl.DataFrame:
    """Every county x month (counties with no gyms get zero counts)."""
    count_cols = ["n_pf_clubs", "n_budget_clubs", "n_premium_clubs", "n_chain_clubs", "n_other_gyms", "n_all_gyms"]
    vintages = acs_for_month(pl.DataFrame({"month": months}), acs["acs_year"].unique().to_list(), fixed_acs_year)
    # Share of a market's gyms inside the NYC DMA: 0 or 1 except two CT planning regions that straddle it.
    dma = gyms.group_by("county_fips_pr").agg(share_nyc_dma=pl.col("nyc_dma").cast(pl.Float64).mean())
    names = acs.select("county_fips_pr", "county_name", "state").unique()
    return (
        names.join(vintages, how="cross")
        .join(acs.drop("county_name", "state"), on=["county_fips_pr", "acs_year"], how="left", validate="m:1")
        .join(counts, on=["county_fips_pr", "month"], how="left", validate="1:1")
        .join(dma, on="county_fips_pr", how="left", validate="m:1")
        .with_columns(pl.col(count_cols).fill_null(0).cast(pl.Int64))
        .select("county_fips_pr", "county_name", "state", "month", "share_nyc_dma", "acs_year",
                "adult_pop", "median_income", "median_income_moe", *count_cols)
        .sort("county_fips_pr", "month")
    )


def check_against_visits(open_gyms: pl.DataFrame, visits: pl.DataFrame) -> float:
    """Share of chain club-months in Coley's visits file (full months, visits > 0) that we also count as open."""
    seen = visits.filter("full_month", pl.col("visits") > 0).select("club_id", "month").unique()
    ours = open_gyms.select("club_id", "month").unique()
    return seen.join(ours, on=["club_id", "month"], how="semi").height / seen.height


def summary_md(market: pl.DataFrame, brand: pl.DataFrame, nests: pl.DataFrame, agree: float) -> str:
    months = market["month"].unique().sort()
    first, last = months[0], months[-1]
    by_nest = nests.sort("nest", "brand").group_by("nest", maintain_order=True).agg(pl.col("brand").str.join(", "))
    ends = market.filter(pl.col("month").is_in([first, last])).group_by("month").agg(
        pl.col("n_pf_clubs", "n_budget_clubs", "n_premium_clubs", "n_other_gyms", "n_all_gyms").sum()
    ).sort("month")
    rows = "\n".join(
        f"| {r['month']:%b %Y} | {r['n_pf_clubs']:,} | {r['n_budget_clubs']:,} | {r['n_premium_clubs']:,} "
        f"| {r['n_other_gyms']:,} | {r['n_all_gyms']:,} |" for r in ends.iter_rows(named=True)
    )
    straddle = market.filter(pl.col("share_nyc_dma").is_between(0, 1, closed="none")).select(
        "county_fips_pr", "county_name", "share_nyc_dma").unique().sort("county_fips_pr")
    straddle_txt = "; ".join(f"{r['county_name']} ({r['county_fips_pr']}) {r['share_nyc_dma']:.0%}"
                             for r in straddle.iter_rows(named=True))
    return f"""# Part C: market file summary

Built {dt.date.today():%b %d, %Y} by `partC_markets/src/c2_build_markets.py`.

- **Markets:** {market['county_fips_pr'].n_unique()} counties (9 CT planning regions + 62 NY counties) x
  {len(months)} full months ({first:%b %Y} - {last:%b %Y}) = {market.height:,} rows in `market_county_month.parquet`.
- **Brand file:** {brand.height:,} rows (county x month x chain with at least one open club).
- **ACS vintages used:** {", ".join(str(y) for y in sorted(market['acs_year'].unique()))} (5-year).
- **Nests:** {"; ".join(f"{r['nest']}: {r['brand']}" for r in by_nest.iter_rows(named=True))}.
- **Team choices in effect:** NEST_OVERRIDES={NEST_OVERRIDES}, NON_MODEL_BRANDS={NON_MODEL_BRANDS},
  GYM_NAICS={GYM_NAICS}, FIXED_ACS_YEAR={FIXED_ACS_YEAR}.
- **Check vs. Coley's visits file:** {agree:.1%} of chain club-months with visits are counted as open here.
- **CT planning regions that straddle the NYC DMA** (share of gyms inside): {straddle_txt or "none"}.

| Month | PF clubs | Budget chain clubs | Premium chain clubs | Other gyms | All gyms |
|---|---|---|---|---|---|
{rows}
"""


def main() -> None:
    pois = pl.read_parquet(CLEAN / "fitness_pois_ct_ny.parquet")
    visits = pl.read_parquet(CLEAN / "visits_club_month.parquet")
    prices = pl.read_parquet(CLEAN / "prices_chain_month.parquet")
    acs = pl.read_parquet(PART / "aux" / "acs_county_year.parquet")

    months = visits.filter("full_month")["month"].unique().sort()
    nests = nest_by_brand(prices, NEST_OVERRIDES)
    gyms = label_gyms(pois, nests, NON_MODEL_BRANDS, GYM_NAICS)
    print(f"Gyms: {gyms.height:,} of {pois.height:,} POIs "
          f"({pois.height - gyms.height} dropped: missing or out-of-state county, or another NAICS code)")

    outside = set(gyms["county_fips_pr"]) - set(acs["county_fips_pr"])
    assert not outside, f"Gyms in markets with no ACS data: {sorted(outside)}"
    chain_ids = set(visits["club_id"])
    missing = chain_ids - set(pois["club_id"])
    assert not missing, f"{len(missing)} clubs in the visits file are missing from the POI file"

    open_gyms = open_by_month(gyms, months)
    brand = brand_counts(open_gyms)
    market = build_market(acs, market_counts(open_gyms), gyms, months, FIXED_ACS_YEAR)

    assert market.select("county_fips_pr", "month").is_duplicated().sum() == 0, "duplicate market-months"
    assert market.height == acs["county_fips_pr"].n_unique() * len(months), "market grid is incomplete"
    assert market.select(pl.col("adult_pop", "median_income").null_count()).sum_horizontal().item() == 0
    assert (market["n_all_gyms"] == market["n_chain_clubs"] + market["n_other_gyms"]).all()
    agree = check_against_visits(open_gyms, visits)

    market.write_parquet(CLEAN / "market_county_month.parquet")
    brand.write_parquet(CLEAN / "gym_counts_brand_month.parquet")
    (PART / "_out").mkdir(exist_ok=True)
    (PART / "_out" / "c2_market_summary.md").write_text(summary_md(market, brand, nests, agree))
    print(f"Wrote data/clean/market_county_month.parquet ({market.height:,} rows), "
          f"data/clean/gym_counts_brand_month.parquet ({brand.height:,} rows), partC_markets/_out/c2_market_summary.md")
    print(f"Chain club-months with visits that are counted as open: {agree:.1%}")


if __name__ == "__main__":
    main()
