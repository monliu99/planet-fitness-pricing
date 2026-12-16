"""Part D, step 2: check the nested logit estimator on simulated data with known parameters.

Simulates gym markets shaped like the real panel (51 markets x 44 months, 13 brands in 2 nests, brands present
in some markets, clubs opening and closing, one PF-style price change), computes nested logit shares, then
estimates the same regression as d3 by OLS and 2SLS (rival clubs in the nest as the instrument).

Run from the repo root: uv run --project partD_model partD_model/src/d2_sim_check.py
Output: partD_model/_out/d2_sim_check.md
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from d_iv import fit  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "_out"

TRUE = {"alpha": 0.03, "sigma": 0.6, "beta_clubs": 0.8}  # price per $, nesting parameter, ln(clubs)
N_MARKETS, N_MONTHS = 51, 44
BRANDS = pd.DataFrame({
    "brand": [f"B{i}" for i in range(5)] + [f"P{i}" for i in range(8)],
    "nest": ["budget"] * 5 + ["premium"] * 8,
    "base_price": [10, 22, 21, 25, 14, 38, 320, 280, 110, 90, 42, 50, 54],
    "presence": [0.9, 0.2, 0.45, 0.2, 0.1, 0.3, 0.15, 0.1, 0.45, 0.2, 0.12, 0.35, 0.25],
    "quality": [-0.5, -1.3, -1.6, -1.0, -0.6, -0.4, 7.4, 6.2, 0.5, -0.3, -0.2, -0.6, -0.4],
})


def simulate(rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    month_fe = rng.normal(0, 0.05, N_MONTHS)
    for m in range(N_MARKETS):
        dma = m < 20
        for b in BRANDS.itertuples():
            if rng.random() > b.presence:
                continue
            clubs = 1 + rng.poisson(2.5 if b.brand == "B0" else 1.2)
            xi_bm = rng.normal(0, 0.3)  # persistent brand-market quality
            for t in range(N_MONTHS):
                if rng.random() < 0.02:  # openings and closures
                    clubs = max(1, clubs + rng.choice([-1, 1]))
                price = b.base_price
                if b.brand == "B0":  # PF-style: $10 -> $15, earlier in the "DMA"
                    price = 15 if t >= (11 if dma else 17) else 10
                elif rng.random() < 0.01:
                    price = b.base_price * 1.1
                rows.append((m, t, b.brand, b.nest, price, clubs, b.quality, xi_bm, month_fe[t]))
    d = pd.DataFrame(rows, columns=["market", "month", "brand", "nest", "price", "n_clubs", "quality",
                                    "xi_bm", "month_fe"])
    d["xi"] = d["xi_bm"] + rng.normal(0, 0.2, len(d))
    d["delta"] = (-2.0 + d["quality"] + d["month_fe"] - TRUE["alpha"] * d["price"]
                  + TRUE["beta_clubs"] * np.log(d["n_clubs"]) + d["xi"])
    return add_shares(d, TRUE["sigma"])


def add_shares(d: pd.DataFrame, sigma: float) -> pd.DataFrame:
    """Nested logit shares: s_j = s_j|g * s_g, s_g = D_g^(1-sigma) / (1 + sum_h D_h^(1-sigma))."""
    mkt = ["market", "month"]
    d["e"] = np.exp(d["delta"] / (1 - sigma))
    D = d.groupby(mkt + ["nest"])["e"].transform("sum")
    d["within_nest_share"] = d["e"] / D
    Dg = d.groupby(mkt + ["nest"])["e"].sum() ** (1 - sigma)
    denom = 1 + Dg.groupby(level=mkt).sum()
    s_g = (Dg / denom).rename("s_g")
    d = d.join(s_g, on=mkt + ["nest"])
    d["share"] = d["within_nest_share"] * d["s_g"]
    d["s0"] = 1 - d.groupby(mkt)["share"].transform("sum")
    d["y"] = np.log(d["share"]) - np.log(d["s0"])
    d["ln_s_jg"] = np.log(d["within_nest_share"])
    d["ln_n_clubs"] = np.log(d["n_clubs"])
    nest_clubs = d.groupby(mkt + ["nest"])["n_clubs"].transform("sum")
    d["n_rival_same_nest"] = nest_clubs - d["n_clubs"]
    return d


SPECS = {
    "OLS": dict(endog=None, instruments=None),
    "2SLS": dict(endog=["ln_s_jg"], instruments=["n_rival_same_nest"]),
}


def estimate(d: pd.DataFrame) -> dict:
    out = {}
    for name, spec in SPECS.items():
        exog = ["price", "ln_n_clubs"] + ([] if spec["endog"] else ["ln_s_jg"])
        f = fit(d, "y", exog, spec["endog"], spec["instruments"], fe=["brand", "month"], cluster="market")
        t = f.table()
        out[name] = {"alpha": -t.loc["price", "coef"], "alpha_se": t.loc["price", "se"],
                     "sigma": t.loc["ln_s_jg", "coef"], "sigma_se": t.loc["ln_s_jg", "se"],
                     "beta_clubs": t.loc["ln_n_clubs", "coef"], "beta_clubs_se": t.loc["ln_n_clubs", "se"],
                     "F": f.first_stage_f}
    return out


def main(n_draws: int = 100) -> None:
    rng = np.random.default_rng(20261212)
    one = simulate(rng)
    res = []
    for r in range(n_draws):
        d = one if r == 0 else simulate(rng)
        for name, e in estimate(d).items():
            res.append({"draw": r, "estimator": name, **e})
    res = pd.DataFrame(res)

    lines = ["# Part D: simulation check of the nested logit estimator", "",
             f"Built by `partD_model/src/d2_sim_check.py`. {n_draws} simulated panels shaped like the real one "
             f"({N_MARKETS} markets x {N_MONTHS} months, 13 brands in 2 nests; one draw has {len(one):,} rows, "
             f"mean inside share {1 - one.groupby(['market', 'month']).s0.first().mean():.0%}). Persistent "
             "brand-market quality shocks make the within-nest share endogenous. Regression: "
             "y = -alpha price + sigma ln(s_j|g) + beta ln(clubs) + brand FE + month FE; SEs clustered by market.",
             "", "| Estimator | Parameter | True | Mean estimate | Bias | SD across draws | Mean SE | 95% CI coverage |",
             "|---|---|---|---|---|---|---|---|"]
    for name in SPECS:
        r = res[res.estimator == name]
        for p in ["alpha", "sigma", "beta_clubs"]:
            cover = ((r[p] - 1.96 * r[f"{p}_se"] <= TRUE[p]) & (TRUE[p] <= r[p] + 1.96 * r[f"{p}_se"])).mean()
            lines.append(f"| {name} | {p} | {TRUE[p]} | {r[p].mean():.4f} | {r[p].mean() - TRUE[p]:+.4f} | "
                         f"{r[p].std():.4f} | {r[f'{p}_se'].mean():.4f} | {cover:.0%} |")
    f = res.loc[res.estimator == "2SLS", "F"]
    lines += ["", f"First-stage F (rival clubs in the nest, cluster-robust): median {f.median():.0f}, "
              f"min {f.min():.0f}.", ""]
    OUT.mkdir(exist_ok=True)
    (OUT / "d2_sim_check.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 100)
