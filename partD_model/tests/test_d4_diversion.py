"""Diversion ratios: sum to 1, and match the logit formula when sigma = 0."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from d4_diversion import diversion_one  # noqa: E402


def market(shares, nests):
    d = pd.DataFrame({"brand": list(shares), "share": list(shares.values()), "nest": nests})
    d["s0"] = 1 - d["share"].sum()
    return d


def test_sums_to_one():
    mm = market({"Planet Fitness": 0.12, "Crunch": 0.03, "Blink": 0.02, "Equinox": 0.04}, ["budget"] * 3 + ["premium"])
    for sigma in (0.0, 0.3, 0.7):
        assert np.isclose(diversion_one(mm, sigma, "share", "s0").drop("_D").sum(), 1)


def test_logit_is_share_proportional():
    mm = market({"Planet Fitness": 0.12, "Crunch": 0.03, "Equinox": 0.04}, ["budget", "budget", "premium"])
    d = diversion_one(mm, 0.0, "share", "s0")
    assert np.isclose(d["Crunch"], 0.03 / (1 - 0.12))
    assert np.isclose(d["No chain gym"], 0.81 / (1 - 0.12))


def test_nesting_shifts_diversion_into_the_nest():
    mm = market({"Planet Fitness": 0.12, "Crunch": 0.03, "Equinox": 0.04}, ["budget", "budget", "premium"])
    assert diversion_one(mm, 0.5, "share", "s0")["Crunch"] > diversion_one(mm, 0.0, "share", "s0")["Crunch"]
