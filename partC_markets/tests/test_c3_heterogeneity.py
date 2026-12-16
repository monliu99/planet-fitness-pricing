"""Tests for c3_heterogeneity: recover known group effects from simulated data, then check the real data
still reproduces Coley's baseline DiD (slide 5)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partC_markets" / "src"))

import c3_heterogeneity as c3  # noqa: E402  (also puts partB_visits/src on the path)

b4 = c3.b4

# True effects of the price increase on log PF visits, by region x income group
TRUTH = {("dma", True): 0.10, ("dma", False): -0.05, ("rest", True): 0.00, ("rest", False): 0.05}


def simulate(seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    months = pd.date_range("2023-02-01", "2026-09-01", freq="MS")
    markets = pd.DataFrame({
        "county_fips_pr": [f"36{i:03d}" for i in range(12)],
        "nyc_dma": [True] * 6 + [False] * 6,
        "median_income": [50e3, 60e3, 70e3, 120e3, 130e3, 140e3] * 2,   # 3 low + 3 high per region
        "budget_rivals": [1, 2, 3, 10, 11, 12] * 2,
        "all_rivals": [100, 200, 300, 400, 500, 600] * 2,
    })
    clubs = []
    for m in markets.itertuples():
        for j in range(10):
            brand = "Planet Fitness" if j < 4 else ("Crunch" if j % 2 else "Equinox")
            clubs.append(dict(club_id=f"{m.county_fips_pr}_{j}", brand=brand, county_fips_pr=m.county_fips_pr,
                              county_fips=m.county_fips_pr, nyc_dma=m.nyc_dma, club_fe=rng.normal(9, 0.5)))
    clubs = pd.DataFrame(clubs)
    month_fe = pd.Series(rng.normal(0, 0.1, len(months)), index=months)
    season = {(b, k): rng.normal(0, 0.1) for b in clubs["brand"].unique() for k in range(1, 13)}
    d = clubs.merge(pd.DataFrame({"month": months}), how="cross")
    high = d["county_fips_pr"].map(markets.set_index("county_fips_pr")["median_income"] > 100e3)
    event = np.where(d["nyc_dma"], pd.Timestamp("2024-01-01"), pd.Timestamp("2024-07-01"))
    post = (d["brand"] == "Planet Fitness") & (d["month"] >= event)
    effect = [TRUTH[("dma" if dma else "rest", h)] if p else 0.0
              for dma, h, p in zip(d["nyc_dma"], high, post)]
    logv = (d["club_fe"] + d["month"].map(month_fe)
            + [season[(b, m.month)] for b, m in zip(d["brand"], d["month"])]
            + np.array(effect) + rng.normal(0, 0.02, len(d)))
    d = d.assign(visits=np.exp(logv), full_month=True, month=d["month"].dt.date).drop(columns="club_fe")
    out = b4.load_month_frame(d)
    return out.merge(markets.drop(columns="nyc_dma"), on="county_fips_pr", validate="m:1")


@pytest.mark.parametrize("spec", ["baseline", "group x month FE", "control without Blink"])
def test_recovers_group_effects(spec):
    t = c3.estimate(simulate(), "income", spec).set_index(["region", "group"])
    for (reg, is_high), true in TRUTH.items():
        assert t.loc[(reg, "high" if is_high else "low"), "coef"] == pytest.approx(true, abs=0.015)
    assert t.loc[("dma", "high - low"), "coef"] == pytest.approx(0.15, abs=0.02)
    assert t.loc[("dma", "high"), "n_pf_clubs"] == 12 and t.loc[("dma", "high"), "n_markets"] == 3


def test_groups_split_within_region_at_pf_median():
    g, medians = c3.add_groups(simulate(), "median_income")
    assert medians.to_dict() == {"dma": 95e3, "rest": 95e3}
    pf = g[g["pf"] == 1].drop_duplicates("club_id")
    assert pf.groupby("region")["high"].sum().to_dict() == {"dma": 12, "rest": 12}


@pytest.mark.skipif(not (ROOT / "data" / "clean" / "market_county_month.parquet").exists(),
                    reason="run c2_build_markets.py first")
def test_real_data_reproduces_coley():
    c3.check_matches_coley(c3.load())   # raises if the baseline DiD no longer matches slide 5


@pytest.mark.skipif(not (ROOT / "data" / "clean" / "visits_club_month.parquet").exists(),
                    reason="needs Coley's visits file")
def test_duplicate_list_is_hollys_and_in_visits():
    ids = c3.duplicate_ids()   # raises if Holly's file and our copy disagree
    assert len(ids) == 62
    clubs = set(pd.read_parquet(ROOT / "data" / "clean" / "visits_club_month.parquet", columns=["club_id"])["club_id"])
    assert ids <= clubs
