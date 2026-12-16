"""Tests for c2_build_markets: unit tests on tiny inputs, then checks on the real output."""
import datetime as dt
import sys
from pathlib import Path

import polars as pl
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partC_markets" / "src"))

import c2_build_markets as c2  # noqa: E402

D = dt.date
MONTHS = pl.Series("month", [D(2023, 2, 1), D(2023, 3, 1), D(2023, 4, 1), D(2025, 6, 1)])
PRICES = pl.DataFrame({
    "brand": ["Planet Fitness", "Planet Fitness", "Crunch", "Equinox"],
    "nest": ["budget", "budget", "budget", "premium"],
})


def pois(rows):
    cols = ["club_id", "brand", "county_fips_pr", "nyc_dma", "naics_code", "first_week", "last_week"]
    return pl.DataFrame([dict(zip(cols, r)) for r in rows], schema={
        "club_id": pl.String, "brand": pl.String, "county_fips_pr": pl.String, "nyc_dma": pl.Boolean,
        "naics_code": pl.String, "first_week": pl.Date, "last_week": pl.Date})


GYMS = pois([
    # seen Jan 30 - Mar 27, 2023: open Feb and Mar, not Apr
    ("pf1", "Planet Fitness", "36061", True, "713940", D(2023, 1, 30), D(2023, 3, 27)),
    # opens the week of Mar 6, 2023 and stays open
    ("cr1", "Crunch", "36061", True, "713940", D(2023, 3, 6), D(2026, 9, 28)),
    ("eq1", "Equinox", "36061", True, "713940", D(2023, 1, 2), D(2026, 9, 28)),
    ("in1", "Other", "09170", False, "713940", D(2023, 1, 2), D(2026, 9, 28)),
    ("oos", "Other", "34037", False, "713940", D(2023, 1, 2), D(2026, 9, 28)),   # NJ: dropped
    ("nul", "Other", None, False, "713940", D(2023, 1, 2), D(2026, 9, 28)),      # no county: dropped
    ("pet", "Other", "09170", False, "812910", D(2023, 1, 2), D(2026, 9, 28)),   # not a gym NAICS: dropped
])

ACS = pl.DataFrame({
    "county_fips_pr": ["36061", "36061", "09170", "09170", "36005", "36005"],
    "county_name": ["New York County"] * 2 + ["South Central CT"] * 2 + ["Bronx County"] * 2,
    "state": ["NY", "NY", "CT", "CT", "NY", "NY"],
    "acs_year": pl.Series([2023, 2024] * 3, dtype=pl.Int32),
    "adult_pop": [1_400_000, 1_403_000, 459_000, 458_975, 1_060_000, 1_063_287],
    "total_pop": [1_600_000, 1_610_000, 560_000, 561_000, 1_380_000, 1_385_000],
    "median_income": [100_000.0, 103_931.0, 85_000.0, 88_197.0, 46_000.0, 48_676.0],
    "median_income_moe": [1_000.0] * 6,
})


def build(overrides=None, non_model=(), fixed=None):
    nests = c2.nest_by_brand(PRICES, overrides or {})
    gyms = c2.label_gyms(GYMS, nests, list(non_model), c2.GYM_NAICS)
    open_gyms = c2.open_by_month(gyms, MONTHS)
    market = c2.build_market(ACS, c2.market_counts(open_gyms), gyms, MONTHS, fixed)
    return gyms, open_gyms, market


def cell(market, fips, month, col):
    return market.filter(pl.col("county_fips_pr") == fips, pl.col("month") == month)[col].item()


def test_drops_out_of_state_missing_county_and_non_gym():
    gyms, _, _ = build()
    assert sorted(gyms["club_id"]) == ["cr1", "eq1", "in1", "pf1"]


def test_open_window_by_month():
    _, open_gyms, _ = build()
    months = lambda cid: sorted(open_gyms.filter(pl.col("club_id") == cid)["month"])  # noqa: E731
    assert months("pf1") == [D(2023, 2, 1), D(2023, 3, 1)]
    assert months("cr1") == [D(2023, 3, 1), D(2023, 4, 1), D(2025, 6, 1)]


def test_counts_by_nest_and_totals():
    _, _, market = build()
    assert cell(market, "36061", D(2023, 2, 1), "n_pf_clubs") == 1
    assert cell(market, "36061", D(2023, 2, 1), "n_budget_clubs") == 1   # PF only; Crunch not open yet
    assert cell(market, "36061", D(2023, 3, 1), "n_budget_clubs") == 2   # PF + Crunch
    assert cell(market, "36061", D(2023, 4, 1), "n_budget_clubs") == 1   # PF gone
    assert cell(market, "36061", D(2023, 4, 1), "n_premium_clubs") == 1
    assert cell(market, "09170", D(2023, 4, 1), "n_other_gyms") == 1
    assert (market["n_all_gyms"] == market["n_chain_clubs"] + market["n_other_gyms"]).all()


def test_full_grid_with_zero_counts():
    _, _, market = build()
    assert market.height == 3 * len(MONTHS)                      # every county x month, even with no gyms
    assert cell(market, "36005", D(2023, 2, 1), "n_all_gyms") == 0
    assert market["adult_pop"].null_count() == 0


def test_nest_override_and_non_model_brand():
    _, _, moved = build(overrides={"Crunch": "premium"})
    assert cell(moved, "36061", D(2023, 3, 1), "n_budget_clubs") == 1
    assert cell(moved, "36061", D(2023, 3, 1), "n_premium_clubs") == 2
    _, _, dropped = build(non_model=["Crunch"])
    assert cell(dropped, "36061", D(2023, 3, 1), "n_budget_clubs") == 1
    assert cell(dropped, "36061", D(2023, 3, 1), "n_other_gyms") == 1   # Crunch now counted as other


def test_bad_team_choices_fail_loudly():
    with pytest.raises(AssertionError):
        c2.nest_by_brand(PRICES, {"Crunch": "mid"})
    with pytest.raises(AssertionError):
        c2.nest_by_brand(PRICES, {"Crunchh": "premium"})


def test_acs_vintage_rule():
    _, _, market = build()
    assert cell(market, "36061", D(2023, 2, 1), "acs_year") == 2023
    assert cell(market, "36061", D(2025, 6, 1), "acs_year") == 2024   # capped at the newest vintage
    _, _, fixed = build(fixed=2024)
    assert set(fixed["acs_year"]) == {2024}


def test_share_nyc_dma():
    _, _, market = build()
    assert cell(market, "36061", D(2023, 2, 1), "share_nyc_dma") == 1.0
    assert cell(market, "09170", D(2023, 2, 1), "share_nyc_dma") == 0.0


# ---- checks on the real output ----------------------------------------------------------------------------------
OUT = ROOT / "data" / "clean" / "market_county_month.parquet"
BRAND = ROOT / "data" / "clean" / "gym_counts_brand_month.parquet"


@pytest.mark.skipif(not OUT.exists(), reason="run c2_build_markets.py first")
def test_real_output():
    m = pl.read_parquet(OUT)
    b = pl.read_parquet(BRAND)
    assert m.select("county_fips_pr", "month").is_duplicated().sum() == 0
    assert m["county_fips_pr"].n_unique() == 71                     # 9 CT planning regions + 62 NY counties
    assert m.height == 71 * m["month"].n_unique()
    assert m.select(pl.col("adult_pop", "median_income").null_count()).sum_horizontal().item() == 0
    assert m["county_fips_pr"].str.slice(0, 2).is_in(["09", "36"]).all()
    pf = m.group_by("month").agg(pl.col("n_pf_clubs").sum())["n_pf_clubs"]
    assert pf.min() >= 180 and pf.max() <= 215                       # Coley: PF grows 185 -> 207
    s = b.group_by("county_fips_pr", "month").agg(pl.col("n_clubs").sum()).join(
        m.select("county_fips_pr", "month", "n_chain_clubs"), on=["county_fips_pr", "month"])
    assert (s["n_clubs"] == s["n_chain_clubs"]).all()
