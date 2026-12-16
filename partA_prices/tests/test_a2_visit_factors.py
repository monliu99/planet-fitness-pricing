"""Tests for a2_visit_factors: calibration on a tiny synthetic panel, then checks on the real output."""
import datetime as dt
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partA_prices" / "src"))

import a2_visit_factors as a2  # noqa: E402

OUT = ROOT / "data" / "clean" / "visits_to_members.csv"


def panel():
    rows = []
    for club, brand, v in [("p1", "Planet Fitness", 1000), ("p2", "Planet Fitness", 3000),
                           ("l1", "Life Time", 500), ("l2", "Life Time", 700)]:
        for m in pd.date_range("2024-01-01", "2024-12-01", freq="MS"):
            summer = m.month in (6, 7, 8)
            rows.append({"club_id": club, "brand": brand, "month": m.date(), "full_month": True,
                         "visits": v * (10 if summer else 1)})
    rows.append({"club_id": "p1", "brand": "Planet Fitness", "month": dt.date(2024, 3, 1),
                 "full_month": False, "visits": 99999})  # partial month: must be ignored
    return pd.DataFrame(rows)


def counts():
    return pd.DataFrame({
        "brand": ["Planet Fitness"] * 2 + ["Life Time"] * 2,
        "period_end": ["2023-12-31", "2024-12-31"] * 2,
        "members": [800_000, 1_200_000, 100_000, 140_000],
        "clubs": [100, 100, 100, 100],
    })


def test_factor_is_median_visits_over_members_per_club():
    f = a2.yearly_factors(panel(), counts()).set_index(["brand", "year"])
    pf = f.loc[("Planet Fitness", 2024)]
    assert pf.members_per_club == 10_000           # average of 8,000 and 12,000
    assert pf.advan_median_visits == 2000           # median of 1,000 and 3,000; summer and partial months dropped
    assert pf.visits_per_member == pytest.approx(0.2)
    lt = f.loc[("Life Time", 2024)]
    assert lt.visits_per_member == pytest.approx(600 / 1200)


def test_table_has_yearly_pooled_and_sensitivity_rows():
    t = a2.factor_table(a2.yearly_factors(panel(), counts()))
    assert t[t.row == "year"].note.str.startswith("recommended").all()
    rec = t[t.row == "pooled"].set_index("nest")
    assert set(rec.index) == {"budget", "premium"}
    assert rec.loc["budget", "visits_per_member"] == pytest.approx(0.2)
    sens = t[t.row.str.startswith("sensitivity")]
    assert set(sens.visits_per_member.round(6)) == {0.1, 0.4, 0.25, 1.0}


# ---- checks on the real output -------------------------------------------------------

@pytest.mark.skipif(not OUT.exists(), reason="run a2_visit_factors.py first")
def test_real_output():
    t = pd.read_csv(OUT)
    yearly = t[t.row == "year"]
    assert set(yearly.nest) == {"budget", "premium"}
    assert (yearly.visits_per_member > 0).all()
    assert yearly.groupby("nest").year.nunique().min() >= 3
    assert set(t[t.row == "pooled"].nest) == {"budget", "premium"}
