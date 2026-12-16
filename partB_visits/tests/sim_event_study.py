"""Does src/b4_event_study.py recover known effects with staggered timing? Simulated CT/NY-like panel.

300 clubs (100 PF) x 40 months (Jan 2023 - Apr 2026); ~55% of clubs in the NYC DMA (14 counties, 31 others). log visits = club FE +
month FE (seasonality + panel drift) + county x month shock + AR(1) club noise + a PF-ONLY seasonal cycle
like the real data's (-20% Sep-Dec, +10% Jan-Mar and Jun-Aug). True effects differ by cohort so a
contaminated estimator would show: NYC DMA PF -1%, -2%, ... to -4% from Jan 2024 (event month 0);
other PF -1% ... to -6% from Jul 2024; zero before each. 30 Blink clubs exit Aug-Dec 2024 and 15 clubs
open late (unbalanced, like the real data).

1. One draw through the full CLI (figures + tables in tests/sim_out/), checked against truth.
2. Monte Carlo (--reps): bias and 95% CI coverage of the per-cohort and all-PF DiD and event-study coefs.

Usage: python tests/sim_event_study.py [--reps 200]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import b4_event_study as b4  # noqa: E402

MONTHS = pd.date_range("2023-01-01", "2026-04-01", freq="MS")
BRANDS = ["Planet Fitness"] * 100 + ["Crunch"] * 50 + ["Blink"] * 50 + ["Anytime"] * 50 + \
         ["LA Fitness"] * 25 + ["Orangetheory"] * 25
FULL = {"dma": 0.96, "rest": 0.94}   # long-run level (-4% / -6%)


def true_effect(et: np.ndarray, cohort) -> np.ndarray:
    """Log effect: -1% at k=0, one more point a month, flat at the cohort's long-run level; 0 before."""
    cap = np.where(np.asarray(cohort) == "dma", 4, 6)
    return np.where(et >= 0, np.log(1 - 0.01 * np.minimum(np.nan_to_num(et) + 1, cap)), 0.0)


def simulate(seed: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    n, T = len(BRANDS), len(MONTHS)
    # as in the real panel: 14 DMA counties, 31 other counties with clubs
    dma_c = ["09001"] + [f"36{c:03d}" for c in (5, 27, 47, 59, 61, 71, 79, 81, 85, 87, 103, 111, 119)]
    rest_c = ["09003", "09005", "09007", "09009", "09011", "09013", "09015"] + \
             [f"36{c:03d}" for c in range(1, 49, 2)]
    club = pd.DataFrame({"club_id": [f"c{i:03d}" for i in range(n)], "brand": BRANDS,
                         "county_fips": rng.choice(dma_c + rest_c, n, p=[0.55 / 14] * 14 + [0.45 / 31] * 31),
                         "alpha": rng.normal(8.0, 0.5, n)})
    club["nyc_dma"] = club.county_fips.isin(dma_c)
    club["first"], club["last"] = 0, T - 1
    blink = club.index[club.brand == "Blink"][:30]
    club.loc[blink, "last"] = rng.integers(19, 24, len(blink))   # exits Aug-Dec 2024
    late = rng.choice(club.index.difference(blink), 15, replace=False)
    club.loc[late, "first"] = rng.integers(3, 30, 15)
    m = np.arange(T)
    gamma = 0.08 * np.cos(2 * np.pi * MONTHS.month.to_numpy() / 12) + 0.004 * m + rng.normal(0, 0.03, T)
    counties = club.county_fips.unique()
    cshock = pd.DataFrame(rng.normal(0, 0.03, (len(counties), T)), index=counties)
    e = np.zeros((n, T))
    e[:, 0] = rng.normal(0, 0.08, n)
    for t in range(1, T):
        e[:, t] = 0.5 * e[:, t - 1] + rng.normal(0, 0.07, n)
    pf = (club.brand == "Planet Fitness").to_numpy()
    cohort = np.where(club.nyc_dma, "dma", "rest")
    eff = np.zeros((n, T))
    for c, spec in b4.COHORTS.items():
        et = b4.event_time(pd.Series(MONTHS), spec["event"]).to_numpy()
        eff[cohort == c] = true_effect(et, c)[None, :]
    moy = MONTHS.month.to_numpy()
    pf_season = np.select([np.isin(moy, [9, 10, 11, 12]), np.isin(moy, [1, 2, 3, 6, 7, 8])], [-0.22, 0.09], 0.0)
    logv = (club.alpha.to_numpy()[:, None] + gamma[None, :] + cshock.loc[club.county_fips].to_numpy() + e
            + pf[:, None] * (pf_season[None, :] + eff))
    d = pd.DataFrame({"club_id": np.repeat(club.club_id, T), "brand": np.repeat(club.brand, T),
                      "county_fips": np.repeat(club.county_fips, T), "nyc_dma": np.repeat(club.nyc_dma, T),
                      "month": np.tile(MONTHS, n), "visits": np.round(np.exp(logv.ravel())), "full_month": True,
                      "t": np.tile(m, n), "first": np.repeat(club["first"], T), "last": np.repeat(club["last"], T)})
    d = d[(d.t >= d["first"]) & (d.t <= d["last"])].drop(columns=["t", "first", "last"])
    # weekly: each Monday's week gets ~1/4.35 of its month's visits with extra noise
    wk = pd.DataFrame({"week_start": pd.date_range("2023-01-02", "2026-04-27", freq="W-MON")})
    wk["month"] = wk.week_start.dt.to_period("M").dt.to_timestamp()
    w = d.merge(wk, on="month")
    w["visits"] = np.round(w.visits / 4.35 * np.exp(rng.normal(0, 0.05, len(w))))
    return d, w[["club_id", "brand", "county_fips", "nyc_dma", "week_start", "visits"]]


def truths(dm: pd.DataFrame, cols: list[str]) -> dict[str, float]:
    """True average effect over the club-months each DiD term switches on (as the estimator weights them)."""
    te = true_effect(dm["et"].to_numpy(), dm["cohort"].to_numpy())
    return {c: te[dm[c].to_numpy() == 1].mean() for c in cols}


def es_truth(es: pd.DataFrame, post: int = 24) -> np.ndarray:
    k = es.event_time.to_numpy()
    tr = true_effect(k, es.cohort.to_numpy())
    return np.where(k >= post, np.log(es.cohort.map(FULL).to_numpy()), tr)


def one_draw(out: Path) -> None:
    d, w = simulate(seed=1)
    out.mkdir(parents=True, exist_ok=True)
    d.to_parquet(out / "visits_club_month.parquet", index=False)
    w.to_parquet(out / "visits_club_week.parquet", index=False)
    subprocess.run([sys.executable, str(ROOT / "src/b4_event_study.py"), "--month", str(out / "visits_club_month.parquet"),
                    "--week", str(out / "visits_club_week.parquet"), "--out", str(out)], check=True)
    did = pd.read_csv(out / "b_did_table.csv")
    es = pd.read_csv(out / "b_event_study_coefs.csv")
    dm = b4.load_month(out / "visits_club_month.parquet")
    nd = dm[~dm.transition].copy()
    nd["post_all"] = nd["post"]
    tr = truths(nd, ["post_dma", "post_rest", "post_all", "post_dma_test"])
    base = did[did.spec == "baseline"].drop_duplicates("term").set_index("term")
    imp = did[did.spec == "imputation estimator"].set_index("term")
    print("\nTRUE vs estimated (baseline DiD | imputation):")
    for t, v in tr.items():
        print(f"  {t:14s} truth {v:+.4f}  baseline {base.coef[t]:+.4f} (se {base.se[t]:.4f})"
              + (f"  imputation {imp.coef[t]:+.4f}" if t in imp.index else ""))
    b = es[es.spec == "baseline"].copy()
    b["truth"] = es_truth(b)
    b["covered"] = (b.coef - 1.96 * b.se <= b.truth) & (b.truth <= b.coef + 1.96 * b.se)
    for c, g in b.groupby("cohort"):
        pre, post = g[g.event_time < 0], g[g.event_time >= 0]
        print(f"event study {c}: pre max |coef| {pre.coef.abs().max():.4f}; post max |coef - truth| "
              f"{(post.coef - post.truth).abs().max():.4f}; {g.covered.mean():.0%} of CIs cover the truth")


def monte_carlo(reps: int, post: int = 24) -> None:
    rows = []
    fe = ["club_id", "month", b4.SEASON]
    for r in range(reps):
        d, _ = simulate(seed=1000 + r)
        dm = b4.load_month_frame(d)
        cols = b4.add_es_dummies(dm, post)
        nd = dm[~dm.transition].copy()
        nd["post_all"] = nd["post"]
        tr = truths(nd, ["post_dma", "post_rest", "post_all"])
        res = b4.feols(nd, "logv", b4.POOLED, fe)
        est = pd.concat([res, b4.lincom(res, b4.POOLED, "post_all")]).set_index("term")
        rc = b4.feols(nd, "logv", b4.POOLED, fe, cluster="county_fips")
        estc = pd.concat([rc, b4.lincom(rc, b4.POOLED, "post_all")]).set_index("term")
        naive = b4.feols(nd, "logv", b4.POOLED, ["club_id", "month"])
        naive = b4.lincom(naive, b4.POOLED, "post_all").iloc[0]
        imp = pd.concat(b4.imputation(dm, trend=False)).set_index("term")
        trd = pd.concat(b4.imputation(dm, trend=True)).set_index("term")
        es = b4.feols(dm, "logv", cols, fe)
        parts = es.term.str.split("_", n=2)
        es["cohort"], es["event_time"] = parts.str[1], parts.str[2].astype(int)
        t_es = es_truth(es)
        row = {"naive_err": naive.coef - tr["post_all"], "es_err": (es.coef - t_es).mean(),
               "es_cover": ((es.ci_lo <= t_es) & (t_es <= es.ci_hi)).mean()}
        for t in tr:
            row[f"{t}_err"] = est.coef[t] - tr[t]
            row[f"{t}_se"] = est.se[t]
            row[f"{t}_cover"] = est.ci_lo[t] <= tr[t] <= est.ci_hi[t]
            row[f"{t}_cover_county"] = estc.ci_lo[t] <= tr[t] <= estc.ci_hi[t]
            row[f"{t}_imp_err"] = imp.coef[t] - tr[t]
            row[f"{t}_trend_err"] = trd.coef[t] - tr[t]
            row[f"{t}_trend_cover"] = trd.ci_lo[t] <= tr[t] <= trd.ci_hi[t]
        rows.append(row)
    mc = pd.DataFrame(rows)
    print(f"\nMonte Carlo, {reps} draws (bias = mean estimate - truth, log points):")
    for t in ("post_dma", "post_rest", "post_all"):
        print(f"  {t:10s} DiD bias {mc[f'{t}_err'].mean():+.4f} (sd {mc[f'{t}_err'].std():.4f}, mean SE "
              f"{mc[f'{t}_se'].mean():.4f}), 95% CI coverage {mc[f'{t}_cover'].mean():.1%} "
              f"(county-clustered {mc[f'{t}_cover_county'].mean():.1%}); "
              f"imputation bias {mc[f'{t}_imp_err'].mean():+.4f}; with-trend spec: bias "
              f"{mc[f'{t}_trend_err'].mean():+.4f}, sd {mc[f'{t}_trend_err'].std():.4f}, "
              f"coverage {mc[f'{t}_trend_cover'].mean():.1%}")
    print(f"  event study mean bias {mc.es_err.mean():+.4f}, avg coverage {mc.es_cover.mean():.1%}; "
          f"naive all-PF DiD without chain seasonality: bias {mc.naive_err.mean():+.4f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=200)
    a = ap.parse_args()
    one_draw(ROOT / "tests/sim_out")
    if a.reps:
        monte_carlo(a.reps)
