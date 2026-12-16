"""Tests for a1_build_prices: unit tests on tiny inputs, then checks on the real output."""
import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partA_prices" / "src"))

import a1_build_prices as a1  # noqa: E402

OUT = ROOT / "data" / "clean" / "prices_chain_month.parquet"
COLS = ["brand", "series", "tier", "base_price", "annual_fee", "valid_from", "valid_to",
        "location", "source_url", "confidence", "note"]


def events(rows, **extra):
    df = pd.DataFrame([dict(zip(COLS, r)) for r in rows])
    for k, v in extra.items():
        df[k] = v
    return df


def bc(*triples):
    return pd.DataFrame(triples, columns=["brand", "state", "county_fips"])


def pf_events():
    return events([
        ("Planet Fitness", "base", "Classic", 10.0, 49.0, "2023-01-01", "2024-06-27", "US", "u1", "high", ""),
        ("Planet Fitness", "base", "Classic", 15.0, 49.0, "2024-06-28", "2026-10-31", "US", "u2", "high", ""),
        ("Planet Fitness", "base", "Classic test", 14.99, 49.0, "2023-12-15", "2024-06-27", "NY DMA", "u3", "high", ""),
        ("Planet Fitness", "promo", "Classic promo", 10.0, None, "2026-08-31", "2026-09-10", "US", "u4", "high", ""),
        ("Crunch", "base", "Base", 9.99, 49.0, "2023-01-01", "2026-10-31", "NY", "u5", "medium", ""),
    ], state="both", region=["", "", "ny_dma", "", ""])


REGIONS = {"ny_dma": {"09001", "36061"}}
PAIRS = bc(("Planet Fitness", "CT", "09009"), ("Planet Fitness", "CT", "09001"), ("Crunch", "NY", "36061"))


def built():
    return a1.build(pf_events(), PAIRS, REGIONS)


def price(df, brand, county, month):
    return df[(df.brand == brand) & (df.county_fips == county) & (df.month == month)].iloc[0]


def test_change_shows_from_first_full_month():
    df = built()
    assert price(df, "Planet Fitness", "09009", dt.date(2024, 6, 1)).base_price == 10.0
    jul = price(df, "Planet Fitness", "09009", dt.date(2024, 7, 1))
    assert jul.base_price == 15.0 and jul.source == "u2"


def test_region_spell_overrides_statewide_only_inside_region():
    df = built()
    assert price(df, "Planet Fitness", "09001", dt.date(2024, 1, 1)).base_price == 14.99  # Fairfield, NY DMA
    assert price(df, "Planet Fitness", "09001", dt.date(2024, 1, 1)).price_region == "ny_dma"
    assert price(df, "Planet Fitness", "09009", dt.date(2024, 1, 1)).base_price == 10.0   # New Haven
    assert price(df, "Planet Fitness", "09001", dt.date(2023, 12, 1)).base_price == 10.0   # test starts Dec 15: first full month is Jan
    assert price(df, "Planet Fitness", "09001", dt.date(2024, 7, 1)).base_price == 15.0


def test_one_row_per_pair_month_and_date_type():
    df = built()
    assert len(df) == 3 * 46
    assert not df.duplicated(["brand", "county_fips", "month"]).any()
    assert df.month.min() == dt.date(2023, 1, 1) and df.month.max() == dt.date(2026, 10, 1)
    assert all(isinstance(m, dt.date) and not isinstance(m, dt.datetime) for m in df.month)


def test_promo_counts_days_and_leaves_base_alone():
    df = built()
    aug = price(df, "Planet Fitness", "09009", dt.date(2026, 8, 1))
    sep = price(df, "Planet Fitness", "09009", dt.date(2026, 9, 1))
    assert (aug.promo_price, aug.promo_days, aug.base_price) == (10.0, 1, 15.0)
    assert (sep.promo_price, sep.promo_days) == (10.0, 10)
    assert pd.isna(price(df, "Planet Fitness", "09009", dt.date(2026, 7, 1)).promo_price)


def test_region_promo_beats_statewide_promo():
    ev = pd.concat([pf_events(), events([
        ("Planet Fitness", "promo", "DMA promo", 1.0, None, "2026-08-01", "2026-09-30", "NY DMA", "u6", "high", ""),
    ], state="both", region="ny_dma")], ignore_index=True)
    df = a1.build(ev, PAIRS, REGIONS)
    assert price(df, "Planet Fitness", "09001", dt.date(2026, 9, 1)).promo_price == 1.0   # in the DMA
    assert price(df, "Planet Fitness", "09009", dt.date(2026, 9, 1)).promo_price == 10.0  # outside


def test_nest_fixed_per_brand_from_jan_2024():
    ev = events([
        ("Crunch", "base", "Base", 24.99, None, "2023-01-01", "2024-12-31", "NY", "u", "high", ""),
        ("Crunch", "base", "Base", 29.99, None, "2025-01-01", "2026-10-31", "NY", "u", "high", ""),
        ("Equinox", "base", "All Access", 310.0, None, "2023-01-01", "", "NY", "u", "high", ""),
    ])
    df = a1.build(ev, bc(("Crunch", "NY", "36061"), ("Equinox", "NY", "36061")))
    assert set(df[df.brand == "Crunch"].nest) == {"budget"}  # crosses $25 in 2025 but keeps its Jan 2024 nest
    assert set(df[df.brand == "Equinox"].nest) == {"premium"}


def test_state_specific_spells():
    ev = events([
        ("Orangetheory", "base", "Basic", 119.0, None, "2023-01-01", "", "NYC", "u1", "high", ""),
        ("Orangetheory", "base", "Basic", 79.0, None, "2023-01-01", "", "Stamford", "u2", "high", ""),
    ], state=["NY", "CT"])
    df = a1.build(ev, bc(("Orangetheory", "CT", "09001"), ("Orangetheory", "NY", "36061")))
    assert set(df[df.state == "CT"].base_price) == {79.0}
    assert set(df[df.state == "NY"].base_price) == {119.0}


def test_gap_in_base_spells_raises():
    ev = events([
        ("Crunch", "base", "Base", 9.99, None, "2023-01-01", "2024-01-31", "NY", "u", "high", ""),
        ("Crunch", "base", "Base", 12.99, None, "2024-03-01", "2026-10-31", "NY", "u", "high", ""),
    ])
    with pytest.raises(ValueError, match="no base price"):
        a1.build(ev, bc(("Crunch", "NY", "36061")))


def test_overlapping_spells_raise():
    ev = events([
        ("Crunch", "base", "Base", 9.99, None, "2023-01-01", "2024-06-30", "NY", "u", "high", ""),
        ("Crunch", "base", "Base", 12.99, None, "2024-01-01", "2026-10-31", "NY", "u", "high", ""),
    ])
    with pytest.raises(ValueError, match="overlap"):
        a1.build(ev, bc(("Crunch", "NY", "36061")))


def test_missing_brand_and_unknown_region_raise():
    with pytest.raises(ValueError, match="Blink"):
        a1.build(pf_events(), bc(("Blink", "NY", "36005")), REGIONS)
    with pytest.raises(ValueError, match="unknown region"):
        a1.build(pf_events(), PAIRS, {})


# ---- checks on the real output -------------------------------------------------------

real = pytest.mark.skipif(not OUT.exists(), reason="run a1_build_prices.py first")


@real
def test_real_output_contract():
    df = pd.read_parquet(OUT)
    pairs = pd.read_csv(a1.BRAND_COUNTIES, dtype={"county_fips": str})
    assert {"brand", "state", "county_fips", "month", "base_price", "nest", "source"} <= set(df.columns)
    assert set(zip(df.brand, df.county_fips)) == set(zip(pairs.brand, pairs.county_fips))
    assert len(df) == len(pairs) * 46
    assert not df.duplicated(["brand", "county_fips", "month"]).any()
    assert all(isinstance(m, dt.date) and not isinstance(m, dt.datetime) for m in df.month)
    assert df.base_price.notna().all() and (df.base_price > 0).all()
    assert df.source.str.startswith("http").all()
    assert (df.groupby("brand").nest.nunique() == 1).all()
    jan24 = df[df.month == dt.date(2024, 1, 1)].groupby("brand").agg(p=("base_price", "mean"), nest=("nest", "first"))
    assert ((jan24.p <= a1.BUDGET_CUTOFF) == (jan24.nest == "budget")).all()


@real
def test_real_pf_prices():
    df = pd.read_parquet(OUT)
    pf = df[df.brand == "Planet Fitness"]
    new_haven = pf[pf.county_fips == "09009"].set_index("month").base_price
    assert new_haven[dt.date(2024, 6, 1)] == 10.0 and new_haven[dt.date(2024, 7, 1)] == 15.0
    manhattan = pf[pf.county_fips == "36061"].set_index("month").base_price
    assert manhattan[dt.date(2023, 12, 1)] == 10.0  # DMA test started Dec 15: Jan 2024 is the first full month
    assert manhattan[dt.date(2024, 1, 1)] == 14.99 and manhattan[dt.date(2024, 7, 1)] == 15.0


@real
def test_real_pairs_match_coley_file():
    visits = ROOT / "data" / "clean" / "visits_club_month.parquet"
    if not visits.exists():
        pytest.skip("Coley's visits file not on this branch")
    v = pd.read_parquet(visits, columns=["brand", "county_fips"]).drop_duplicates()
    pairs = pd.read_csv(a1.BRAND_COUNTIES, dtype={"county_fips": str})
    assert set(zip(v.brand, v.county_fips)) == set(zip(pairs.brand, pairs.county_fips))
