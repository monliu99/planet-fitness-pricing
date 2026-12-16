"""Tests for a3_first_stage on simulated data with known parameters.

Run with Holly's environment (a3 imports her estimator):
uv run --project partD_model --group dev pytest partA_prices/tests/test_a3_first_stage.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partA_prices" / "src"))
sys.path.insert(0, str(ROOT / "partD_model" / "src"))

import a3_first_stage as a3  # noqa: E402
from d_iv import fit  # noqa: E402

PI, SIGMA = -0.5, 0.5  # planted first-stage coefficient and nesting parameter


def panel(seed: int = 7, markets: int = 40, brands: int = 6, months: int = 12) -> pd.DataFrame:
    """Linear triangular system: ln_s_jg = PI * z + controls + FE + v; y = SIGMA * ln_s_jg + ... + u, u correlated with v."""
    rng = np.random.default_rng(seed)
    m, b, t = np.meshgrid(np.arange(markets), np.arange(brands), np.arange(months), indexing="ij")
    m, b, t = m.ravel(), b.ravel(), t.ravel()
    n = len(m)
    brand_fe, month_fe = rng.normal(0, 1, brands), rng.normal(0, 0.5, months)
    z = rng.normal(3, 1, n)
    price = 20 + 5 * b + rng.normal(0, 2, n)
    ln_clubs = rng.normal(0, 0.5, n)
    v = rng.normal(0, 1, n)
    u = 0.6 * v + rng.normal(0, 0.8, n)
    x1 = PI * z + 0.02 * price + 0.3 * ln_clubs + brand_fe[b] + month_fe[t] + v
    y = SIGMA * x1 - 0.01 * price + 0.5 * ln_clubs + brand_fe[b] - month_fe[t] + u
    return pd.DataFrame({"county_fips_pr": [f"m{i:02d}" for i in m], "brand": [f"b{i}" for i in b],
                         "month": [f"t{i:02d}" for i in t], "y": y, "ln_s_jg": x1, "price": price,
                         "ln_n_clubs": ln_clubs, "n_rival_same_nest": z})


def test_first_stage_recovers_planted_coefficient():
    r = a3.first_stage_independent(panel(), ["brand", "month"])
    assert r["coef"] == pytest.approx(PI, abs=3 * r["se"])
    assert r["f"] > 100  # strong by construction


def test_independent_first_stage_matches_holly_fit():
    d = panel()
    for fe in (["brand", "month"], ["brand"], []):
        mine = a3.first_stage_independent(d, fe)
        f = fit(d, "y", a3.EXOG, ["ln_s_jg"], [a3.Z], fe=fe, cluster=a3.CLUSTER)
        coef, se = f.first_stage_coef[a3.Z]
        assert mine["coef"] == pytest.approx(coef, rel=1e-6)
        assert mine["se"] == pytest.approx(se, rel=1e-6)
        assert mine["f"] == pytest.approx(f.first_stage_f, rel=1e-6)


def test_anderson_rubin_set_has_about_95_percent_coverage():
    # one draw misses the true sigma 5% of the time, so check coverage over many draws
    hits = [len(a3.anderson_rubin(panel(seed=s), ["brand", "month"], np.array([SIGMA]))[0]) == 1 for s in range(200)]
    assert 0.90 <= np.mean(hits) <= 0.99
    grid = np.round(np.arange(-1.0, 2.0001, 0.01), 2)
    keep, crit = a3.anderson_rubin(panel(), ["brand", "month"], grid)
    assert crit == pytest.approx(4.091, abs=0.002)  # F(1, 39) with 40 clusters
    assert -1.0 not in keep and 2.0 not in keep  # far-off values are rejected


def test_within_brand_split_separates_markets_from_time():
    d = pd.DataFrame({"brand": ["A"] * 4 + ["B"] * 4,
                      "county_fips_pr": ["m1", "m1", "m2", "m2"] * 2,
                      "price": [10, 10, 20, 20, 5, 7, 5, 7]})  # A varies across markets only, B over time only
    s = a3.within_brand_split(d, "price")
    assert s.loc["A", "over_time"] == 0 and s.loc["A", "across_markets"] > 0
    assert s.loc["B", "across_markets"] == 0 and s.loc["B", "over_time"] > 0


def test_f_critical_values():
    for df, f in ((39, 4.091), (50, 4.034), (10, 4.965), (1000, 3.851)):
        assert a3.f_crit_95(df) == pytest.approx(f, abs=0.003)


def test_intervals_formats_gaps():
    assert a3.intervals(np.array([0.1, 0.11, 0.12, 0.5, 0.51]), 0.01) == "[0.10, 0.12] and [0.50, 0.51]"
    assert a3.intervals(np.array([]), 0.01) == "empty"
