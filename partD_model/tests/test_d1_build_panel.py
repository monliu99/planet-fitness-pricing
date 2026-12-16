"""Checks on data/clean/estimation_panel.parquet. Run: uv run --project partD_model pytest partD_model/tests"""

from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
KEY = ["county_fips_pr", "brand", "month"]
MKT = ["county_fips_pr", "month"]


@pytest.fixture(scope="module")
def panel() -> pd.DataFrame:
    return pd.read_parquet(CLEAN / "estimation_panel.parquet")


@pytest.fixture(scope="module")
def dropped() -> set:
    d = pd.read_csv(ROOT / "partD_model" / "_out" / "d1_duplicate_clubs.csv", dtype={"club_id": str, "location": str})
    return set(d.loc[~d["keep"], "club_id"])


def test_one_row_per_key(panel):
    assert not panel.duplicated(KEY).any()
    assert panel["month"].map(type).eq(date).all()


def test_months_and_markets(panel):
    assert panel["month"].nunique() == 44
    assert min(panel["month"]) == date(2023, 2, 1) and max(panel["month"]) == date(2026, 9, 1)
    market = pd.read_parquet(CLEAN / "market_county_month.parquet")
    assert set(panel["county_fips_pr"]) <= set(market["county_fips_pr"])


def test_no_missing_core_columns(panel):
    cols = ["nest", "price", "members", "share", "within_nest_share", "ln_s_jg", "y_2x", "adult_pop",
            "median_income", "n_clubs", "n_rival_same_nest"]
    assert panel[cols].notna().all().all()
    assert panel.loc[~panel["s0_le0"], "y"].notna().all()


def test_shares(panel):
    assert (panel["share"] > 0).all()
    assert np.allclose(panel.groupby(MKT)["share"].sum(), panel.groupby(MKT)["inside_share"].first())
    nest_sum = panel.groupby(MKT + ["nest"])["within_nest_share"].sum()
    assert np.allclose(nest_sum, 1)
    assert (panel["s0_2x"] > 0).all()
    ok = ~panel["s0_le0"]
    lhs = panel.loc[ok, "y"]
    rhs = np.log(panel.loc[ok, "share"]) - np.log(panel.loc[ok, "s0"])
    assert np.allclose(lhs, rhs)


def test_members_conserved(panel, dropped):
    v = pd.read_parquet(CLEAN / "visits_club_month.parquet")
    v = v[v["full_month"] & ~v["club_id"].astype(str).isin(dropped)]
    assert np.isclose(panel["visits"].sum(), v["visits"].sum())
    assert panel["n_clubs"].sum() == len(v)


def test_nest_fixed_per_brand(panel):
    assert panel.groupby("brand")["nest"].nunique().eq(1).all()
    assert set(panel["nest"]) == {"budget", "premium"}


def test_pf_prices(panel):
    pf = panel[panel["brand"] == "Planet Fitness"]
    rest = pf[pf["nyc_dma_share"] == 0]
    dma = pf[pf["nyc_dma_share"] == 1]
    assert rest.loc[rest["month"] == date(2024, 6, 1), "price"].eq(10).all()
    assert rest.loc[rest["month"] == date(2024, 7, 1), "price"].eq(15).all()
    assert dma.loc[dma["month"] == date(2023, 12, 1), "price"].eq(10).all()
    assert np.allclose(dma.loc[dma["month"] == date(2024, 3, 1), "price"], 14.99)
    assert pf.loc[pf["month"] == date(2024, 7, 1), "pf_post"].eq(1).all()
    assert panel.loc[panel["brand"] != "Planet Fitness", "pf_post"].eq(0).all()


def test_rival_counts(panel):
    assert (panel["n_rival_same_nest"] >= 0).all()
    nest_total = panel.groupby(MKT + ["nest"])["n_clubs"].transform("sum")
    assert (panel["n_rival_same_nest"] + panel["n_clubs"]).eq(nest_total).all()
    alone = panel["n_brands_in_nest"] == 1
    assert np.allclose(panel.loc[alone, "within_nest_share"], 1)
    assert panel.loc[alone, "n_rival_same_nest"].eq(0).all()


def test_duplicates_dropped_one_per_location():
    d = pd.read_csv(ROOT / "partD_model" / "_out" / "d1_duplicate_clubs.csv", dtype={"club_id": str, "location": str})
    assert d.groupby("location")["keep"].sum().eq(1).all()
    assert d.groupby("location")["brand"].nunique().eq(1).all()
