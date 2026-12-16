"""Event study + DiD: Planet Fitness visits vs competitor chains around PF's Classic Card increase
($10 -> ~$15 for NEW members; members who joined earlier kept $10, so any effect builds up gradually
through new joins). The increase reached CT + NY clubs on two dates (staggered timing):

  NYC DMA ("dma", 115 of 210 PF clubs: NYC, Long Island, Westchester, Hudson Valley, Fairfield County CT):
      $14.99 from ~Dec 15, 2023, a company market test kept at $14.99 even during national sales (Q4 2023
      call, Feb 22, 2024; Wayback club pages), then $15 with the national change. Event month 0 = Jan 2024;
      Dec 2023 (half a month at the new price) gets its own coefficient and is left out of the DiD.
      Also from Jun 28, 2024 a Black Card test at $29.99 here (Part A), so Jan-Jun 2024 (the "test window")
      is the cleanest DMA comparison: only the Classic price had changed.
  Rest of CT + NY ("rest", 95 PF clubs): $10 until the national $15 for new members on Fri 2024-06-28
      (announced on the Q1 call, 2024-05-09). Event month 0 = July 2024; May-June 2024 (announced, not yet
      in effect; people could rush to lock in $10) get their own coefficients and are left out of the DiD.

Club flag `nyc_dma` comes from b3 (same county list as Part A's partA_prices/aux/regions.csv). Competitor
clubs in both regions are the never-treated control group.

Seasonality: PF's visits have a much stronger seasonal cycle than competitors' (New Year joiners; the
free High School Summer Pass in Jun-Aug): PF vs competitors is ~-17% every Sep-Dec and +8..15% every
Jan-Mar and Jun-Aug. Month FE can't absorb a PF-specific cycle, so every spec has chain x calendar-month
FE (brand_moy). In the event study PF's seasonal profile is pinned down by its untreated months (DMA clubs
Feb-Aug 2023, other PF clubs Feb 2023 - Jan 2024), so each post coefficient compares PF with the same
calendar month before its price change, net of competitors.

    log(v_it) = sum_c sum_k b_ck * PF_i * 1[cohort c] * 1[event time = k] + club FE + month FE
                + chain x calendar-month FE + e
        leads (placebo, should be ~0): DMA Sep-Nov 2023 (k = -4..-2); rest Feb-Apr 2024 (k = -5..-3)
        transition: DMA Dec 2023 (k = -1); rest May-Jun 2024 (k = -2, -1)
        k = 0..post (binned at >= post): effect of the increase
    log(v_it) = d_dma * Post_dma + d_rest * Post_rest + same FE   (DiD, transition months dropped;
        one post dummy per cohort, so already-treated clubs never act as controls); "all PF" = the two
        weighted by treated club-months; also year 1 vs year 2+ (whole years keep seasons balanced)
        and, for DMA, the Jan-Jun 2024 test window.

FEs are absorbed by alternating projections (demeaning), then OLS with SEs clustered by club (CR1;
FEs nested in the cluster aren't counted in K, as in fixest). 95% CIs use t(G-1). The baseline DiD is also
reported with SEs clustered by county, which allows for local shocks common to a county's clubs (wider).

Variants: balanced panel, control without Blink (bankrupt Aug 2024), the plan's 7 chains only, county x month
FE (counties with PF and a competitor), region-specific month FE and chain seasonality (DMA vs rest),
weekly DiD, an imputation estimator (every treated cohort x month its own dummy, so only untreated months
fit the FEs) and the same with a linear PF trend per cohort fitted on untreated months (fragile: the DMA
cohort has only 10 untreated months). The naive spec without chain seasonality is reported in the DiD
table only, to show why it matters.

Inputs:  data/clean/visits_club_month.parquet (club_id, brand, county_fips, nyc_dma, month, visits, full_month)
         data/clean/visits_club_week.parquet  (club_id, brand, nyc_dma, week_start, visits)   [optional]
Outputs: _out/b_event_study.png, _out/b_event_study_robust.png, _out/b_trends.png, _out/b_yoy_gap.png,
         _out/b_did_table.csv, _out/b_event_study_coefs.csv

Usage:   python src/b4_event_study.py [--month ...] [--week ...] [--out _out] [--post 24] [--drop clubs.csv]
         --drop: CSV with club_id (+ optional keep); drops those clubs (keep == False), e.g. Part D's duplicate
         Advan POIs: --drop ../partD_model/_out/d1_duplicate_clubs.csv --out _out/dedup
Needs pandas, numpy, scipy, matplotlib, pyarrow (runs on a laptop).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import matplotlib.dates
import numpy as np
import pandas as pd
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

COHORTS = {
    "dma": dict(label="NYC DMA", event=pd.Timestamp("2024-01-01"), price_date=pd.Timestamp("2023-12-15"),
                leads=(-4, -3, -2), transition=(-1,), announce=None,
                price_text="$14.99 for new members\n(test from mid-Dec 2023)"),
    "rest": dict(label="Rest of CT + NY", event=pd.Timestamp("2024-07-01"), price_date=pd.Timestamp("2024-06-28"),
                 leads=(-5, -4, -3), transition=(-2, -1), announce=pd.Timestamp("2024-05-09"),
                 price_text="$15 for new members\n(Jun 28, 2024)"),
}
TREATED = "Planet Fitness"
SEASON = "brand_moy"                # chain x calendar-month FE
POOLED = ["post_dma", "post_rest"]
SPLIT = ["post_dma_y1", "post_dma_y2", "post_rest_y1", "post_rest_y2"]
TEST = ["post_dma_test", "post_dma_after", "post_rest"]
TEST_END = 5                        # DMA test window = event months 0..5 (Jan-Jun 2024)
PLAN_CHAINS = {"Crunch", "Blink", "Anytime", "LA Fitness", "Life Time", "Equinox", "Orangetheory"}  # plan sec. 2
PF_COLOR, COMP_COLOR = "#2a78d6", "#eb6834"
INK, INK2, RULE = "#0b0b0b", "#52514e", "#d9d8d3"


# ---- estimation -------------------------------------------------------------------
def drop_singletons(d: pd.DataFrame, fes: list[str]) -> pd.DataFrame:
    """Drop observations alone in an FE group (repeat until none), as fixest does."""
    while True:
        keep = np.ones(len(d), bool)
        for f in fes:
            keep &= d.groupby(f, observed=True)[f].transform("size").to_numpy() > 1
        if keep.all():
            return d
        d = d[keep]


def demean(M: np.ndarray, codes: list[np.ndarray], tol: float = 1e-9, maxit: int = 10_000) -> np.ndarray:
    """Sweep out each FE's group means in turn until nothing is left to remove."""
    M = M.astype(float).copy()
    counts = [np.bincount(c) for c in codes]
    for _ in range(maxit):
        delta = 0.0
        for c, n in zip(codes, counts):
            for j in range(M.shape[1]):
                m = np.bincount(c, weights=M[:, j], minlength=len(n)) / n
                M[:, j] -= m[c]
                delta = max(delta, np.abs(m).max())
        if delta < tol:
            return M
    raise RuntimeError("FE demeaning did not converge")


def feols(d: pd.DataFrame, y: str, xcols: list[str], fes: list[str], cluster: str = "club_id") -> pd.DataFrame:
    """OLS of y on xcols with absorbed FEs; returns coef, se, t, p, CI and sample sizes.
    The clustered vcov and G are kept in .attrs for lincom()."""
    d = drop_singletons(d.dropna(subset=[y, *xcols]), fes)
    codes = [pd.factorize(d[f])[0] for f in fes]
    Z = demean(d[[y, *xcols]].to_numpy(), codes)
    yt, X = Z[:, 0], Z[:, 1:]
    ok = np.abs(X).max(axis=0) > 1e-8  # regressors absorbed by the FEs (e.g. an empty event-time bin)
    X, names = X[:, ok], [c for c, k in zip(xcols, ok) if k]
    bread = np.linalg.inv(X.T @ X)
    b = bread @ X.T @ yt
    u = yt - X @ b
    g = pd.factorize(d[cluster])[0]
    G = g.max() + 1
    S = np.zeros((G, X.shape[1]))
    np.add.at(S, g, X * u[:, None])
    n = len(d)
    # dof as in fixest: FEs nested in the cluster aren't counted, one level of each other FE is redundant
    free = [f for f in fes if not (d.groupby(f)[cluster].nunique() == 1).all()]
    k = X.shape[1] + sum(d[f].nunique() - 1 for f in free)
    V = bread @ (S.T @ S) @ bread * G / (G - 1) * (n - 1) / (n - k)
    se = np.sqrt(np.diag(V))
    tcrit = stats.t.ppf(0.975, G - 1)
    r = pd.DataFrame({
        "term": names, "coef": b, "se": se, "t": b / se,
        "p": 2 * stats.t.sf(np.abs(b / se), G - 1),
        "ci_lo": b - tcrit * se, "ci_hi": b + tcrit * se,
        "n_obs": n, "n_clubs": d["club_id"].nunique(),
        "n_pf_clubs": d.loc[d["pf"] == 1, "club_id"].nunique(),
        "n_control_clubs": d.loc[d["pf"] == 0, "club_id"].nunique(),
        "n_periods": d["week_start"].nunique() if "week_start" in fes else d["month"].nunique(),
        "n_treat_obs": d[names].sum().to_numpy(),   # club-months switched on by each regressor (weights)
    })
    r.attrs.update(V=V, G=G)
    return r


def lincom(r: pd.DataFrame, terms: list[str], name: str) -> pd.DataFrame:
    """Weighted average of `terms` (weights = their treated club-months), with its clustered SE."""
    a = np.where(r["term"].isin(terms), r["n_treat_obs"], 0.0).astype(float)
    a /= a.sum()
    b, se, G = a @ r["coef"].to_numpy(), np.sqrt(a @ r.attrs["V"] @ a), r.attrs["G"]
    tcrit = stats.t.ppf(0.975, G - 1)
    out = r.iloc[[0]].copy()
    out.attrs = {}
    out[["term", "coef", "se", "t", "p", "ci_lo", "ci_hi", "n_treat_obs"]] = [
        name, b, se, b / se, 2 * stats.t.sf(abs(b / se), G - 1), b - tcrit * se, b + tcrit * se,
        r.loc[r["term"].isin(terms), "n_treat_obs"].sum()]
    return out


def pct(x):
    return 100 * (np.exp(x) - 1)


# ---- data ------------------------------------------------------------------------
def event_time(month: pd.Series, event: pd.Timestamp) -> pd.Series:
    return (month.dt.year - event.year) * 12 + month.dt.month - event.month


def load_month(path: Path) -> pd.DataFrame:
    return load_month_frame(pd.read_parquet(
        path, columns=["club_id", "brand", "county_fips", "nyc_dma", "month", "visits", "full_month"]))


def load_month_frame(d: pd.DataFrame) -> pd.DataFrame:
    """Full months with positive visits; adds PF cohort, event time, post indicators and log visits."""
    d = d[d["full_month"] & (d["visits"] > 0) & d["brand"].notna()].copy()
    d["month"] = pd.to_datetime(d["month"])
    d["pf"] = (d["brand"] == TREATED).astype(int)
    d["region"] = np.where(d["nyc_dma"], "dma", "rest")
    d["cohort"] = np.where(d["pf"] == 1, d["region"], "")
    d["et"] = np.nan
    d["transition"] = False
    for c, k in COHORTS.items():
        m = d["cohort"] == c
        d.loc[m, "et"] = event_time(d.loc[m, "month"], k["event"])
        d.loc[m & d["et"].isin(k["transition"]), "transition"] = True
        d[f"post_{c}"] = (m & (d["et"] >= 0)).astype(int)
        d[f"post_{c}_y1"] = d[f"post_{c}"] * (d["et"] <= 11)
        d[f"post_{c}_y2"] = d[f"post_{c}"] * (d["et"] >= 12)
    d["post"] = d[POOLED].max(axis=1)
    d["post_dma_test"] = d["post_dma"] * (d["et"] <= TEST_END)
    d["post_dma_after"] = d["post_dma"] * (d["et"] > TEST_END)
    d[SEASON] = d["brand"] + "_" + d["month"].dt.month.astype(str)
    d["logv"] = np.log(d["visits"])
    return d.reset_index(drop=True)


def add_es_dummies(d: pd.DataFrame, post: int) -> list[str]:
    """PF cohort x event-time dummies for the placebo leads, the transition months and k = 0..post (binned).
    Other pre months have none: with chain x calendar-month FE they set PF's seasonal profile."""
    k = d["et"].clip(upper=post)
    cols = []
    for c, spec in COHORTS.items():
        for j in (*spec["leads"], *spec["transition"], *range(post + 1)):
            d[f"es_{c}_{j}"] = ((d["cohort"] == c) & (k == j)).astype(float)
            cols.append(f"es_{c}_{j}")
    return cols


def monthly_samples(d: pd.DataFrame):
    """(name, data, fixed effects, run the event study?) for each specification."""
    fe = ["club_id", "month", SEASON]
    yield "baseline", d, fe, True
    T = d["month"].nunique()
    yield "balanced panel", d[d.groupby("club_id")["month"].transform("nunique") == T], fe, True
    yield "control without Blink", d[d["brand"] != "Blink"], fe, True
    if not set(d.loc[d["pf"] == 0, "brand"]) <= PLAN_CHAINS:
        yield "plan chains only", d[(d["pf"] == 1) | d["brand"].isin(PLAN_CHAINS)], fe, True
    mix = d.groupby("county_fips")["pf"].agg(["min", "max"])
    cm = d[d["county_fips"].isin(mix.index[(mix["min"] == 0) & (mix["max"] == 1)])].copy()
    cm["county_month"] = cm["county_fips"] + "_" + cm["month"].dt.strftime("%Y-%m")
    yield "county x month FE", cm, ["club_id", "county_month", SEASON], True
    # DMA vs rest get their own month shocks and chain seasonality. No event study here: every DMA PF
    # club-month from Sep 2023 on has a dummy, so its Sep-Jan seasonal FEs would be collinear with them.
    rg = d.assign(region_month=d["region"] + "_" + d["month"].dt.strftime("%Y-%m"),
                  season_r=d[SEASON] + "_" + d["region"])
    yield "region-specific month FE + seasonality", rg, ["club_id", "region_month", "season_r"], False


def did_rows(s: pd.DataFrame, fes: list[str], name: str, test: bool = False,
             cluster: str = "club_id") -> list[pd.DataFrame]:
    """Per-cohort DiD, the all-PF average, year 1 / year 2+ and (optionally) the DMA test window."""
    s = s[~s["transition"]]
    tag = dict(spec=name, fe=" + ".join(fes))
    r = feols(s, "logv", POOLED, fes, cluster)
    out = [r, lincom(r, POOLED, "post_all")]
    r = feols(s, "logv", SPLIT, fes, cluster)
    out += [r, lincom(r, ["post_dma_y1", "post_rest_y1"], "post_all_y1"),
            lincom(r, ["post_dma_y2", "post_rest_y2"], "post_all_y2")]
    if test:
        out.append(feols(s, "logv", TEST, fes, cluster))
    return [x.assign(**tag) for x in out]


def imputation(d: pd.DataFrame, trend: bool) -> list[pd.DataFrame]:
    """Every treated cohort x event month its own dummy, so the FEs (and PF trends) are fit on untreated
    club-months only (imputation estimator); then averaged over post months, weighted by club-months."""
    s = d.copy()
    cols, post_cols = [], {c: [] for c in COHORTS}
    for c in COHORTS:
        for k in sorted(s.loc[(s["cohort"] == c) & (s["transition"] | (s["post"] == 1)), "et"].unique()):
            col = f"tau_{c}_{int(k)}"
            s[col] = ((s["cohort"] == c) & (s["et"] == k)).astype(float)
            cols.append(col)
            if k >= 0:
                post_cols[c].append(col)
        if trend:   # PF trend per cohort, years since Jan 2023, fit on its untreated months
            s[f"trend_{c}"] = (s["cohort"] == c) * (s["month"] - pd.Timestamp("2023-01-01")).dt.days / 365.25
            cols.append(f"trend_{c}")
    fe = ["club_id", "month", SEASON]
    r = feols(s, "logv", cols, fe)
    name = "with each cohort's PF pre-trend (fragile)" if trend else "imputation estimator"
    out = [lincom(r, post_cols[c], f"post_{c}") for c in COHORTS]
    out.append(lincom(r, post_cols["dma"] + post_cols["rest"], "post_all"))
    if trend:
        out += [r[r["term"] == f"trend_{c}"].copy() for c in COHORTS]
        for x in out:
            x.attrs = {}
    return [x.assign(spec=name, fe=" + ".join(fe)) for x in out]


def estimate(d: pd.DataFrame, week: pd.DataFrame | None, post: int):
    es_cols = add_es_dummies(d, post)
    did, es = [], []
    for name, s, fes, run_es in monthly_samples(d):
        if s["pf"].nunique() < 2:
            print(f"skip {name}: needs PF and control clubs")
            continue
        did += did_rows(s, fes, name, test=name == "baseline")
        if name == "baseline":   # county shocks hit all clubs in a county; ~50 counties (14 in the DMA)
            did += did_rows(s, fes, "baseline, SEs clustered by county", test=True, cluster="county_fips")
        if run_es:
            es.append(feols(s, "logv", es_cols, fes).assign(spec=name))
    if week is not None and week["pf"].nunique() == 2:
        fe = ["club_id", "week_start", SEASON]
        r = feols(week, "logv", POOLED, fe)
        did += [x.assign(spec="weekly", fe=" + ".join(fe)) for x in (r, lincom(r, POOLED, "post_all"))]
    did += imputation(d, trend=False) + imputation(d, trend=True)
    fe = ["club_id", "month"]   # what month FE alone give: PF's own seasonality leaks into the estimate
    did += did_rows(d, fe, "naive: no chain seasonality")[:2]
    for x in did + es:
        x.attrs = {}   # the vcov arrays would break pd.concat's attrs comparison
    did = pd.concat(did, ignore_index=True)
    es = pd.concat(es, ignore_index=True)
    parts = es["term"].str.split("_", n=2)
    es["cohort"], es["event_time"] = parts.str[1], parts.str[2].astype(int)
    for t in (did, es):
        t["pct"], t["pct_lo"], t["pct_hi"] = pct(t["coef"]), pct(t["ci_lo"]), pct(t["ci_hi"])
    return did, es


def load_week(path: Path, months: pd.DataFrame) -> pd.DataFrame | None:
    if not path.exists():
        return None
    w = pd.read_parquet(path, columns=["club_id", "brand", "nyc_dma", "week_start", "visits"])
    w["week_start"] = pd.to_datetime(w["week_start"])
    w = w[(w["visits"] > 0) & w["brand"].notna()
          & (w["week_start"] + pd.Timedelta(days=6) <= months["month"].max() + pd.offsets.MonthEnd(0))].copy()
    w["pf"] = (w["brand"] == TREATED).astype(int)
    w["cohort"] = np.where(w["pf"] == 1, np.where(w["nyc_dma"], "dma", "rest"), "")
    keep = np.ones(len(w), bool)
    for c, k in COHORTS.items():
        m = (w["cohort"] == c).to_numpy()
        # drop the cohort's transition: DMA the week with Dec 15, 2023; rest May 9 .. Jun 30, 2024
        start = k["announce"] if k["announce"] is not None else k["price_date"]
        keep &= ~(m & ((w["week_start"] + pd.Timedelta(days=6) >= start) & (w["week_start"] <= k["price_date"])).to_numpy())
        w[f"post_{c}"] = (m & (w["week_start"] > k["price_date"]).to_numpy()).astype(int)
    w = w[keep].copy()
    w["month"] = w["week_start"].dt.to_period("M").dt.to_timestamp()
    w[SEASON] = w["brand"] + "_" + w["month"].dt.month.astype(str)
    w["logv"] = np.log(w["visits"])
    return w


# ---- figures ---------------------------------------------------------------------
def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(RULE)
    ax.tick_params(colors=INK2, labelsize=10)
    ax.grid(axis="y", color=RULE, linewidth=0.6)
    ax.set_axisbelow(True)


def pct_axis(ax):
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))


def es_panel(ax, e: pd.DataFrame, post: int, cohort: str, color=PF_COLOR):
    spec = COHORTS[cohort]
    e = e.sort_values("event_time")
    ax.axhline(0, color=INK2, linewidth=0.8)
    ax.axvspan(min(spec["transition"]) - 0.5, max(spec["transition"]) + 0.5, color=RULE, alpha=0.45, linewidth=0)
    ax.axvline(-0.5, color=INK2, linewidth=1, linestyle="--")
    ax.fill_between(e["event_time"], e["pct_lo"], e["pct_hi"], color=color, alpha=0.18, linewidth=0)
    ax.plot(e["event_time"], e["pct"], color=color, linewidth=2)
    ax.scatter(e["event_time"], e["pct"], s=22, color=color, zorder=3, edgecolor="white", linewidth=0.8)
    ticks = [min(spec["leads"])] + [t for t in range(0, post + 1, 6) if t <= e["event_time"].max()]
    ax.set_xticks(ticks, [f"≥{t}" if t == post else str(t) for t in ticks])
    pct_axis(ax)
    style(ax)


def did_value(did: pd.DataFrame, spec: str, term: str) -> pd.Series:
    return did[(did["spec"] == spec) & (did["term"] == term)].iloc[0]


def plot_event_study(es: pd.DataFrame, did: pd.DataFrame, out: Path, post: int):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.8), dpi=200, sharey=True)
    for ax, (c, spec) in zip(axes, COHORTS.items()):
        e = es[(es["spec"] == "baseline") & (es["cohort"] == c)]
        es_panel(ax, e, post, c)
        p = did_value(did, "baseline", f"post_{c}")
        y1, y2 = did_value(did, "baseline", f"post_{c}_y1"), did_value(did, "baseline", f"post_{c}_y2")
        ax.set_title(f"{spec['label']}: DiD {p.pct:+.1f}% ({p.pct_lo:+.1f} to {p.pct_hi:+.1f})\n"
                     f"year 1 {y1.pct:+.1f}%, year 2+ {y2.pct:+.1f}%", loc="left", fontsize=10.5, color=INK)
        ax.annotate(spec["price_text"], xy=(-0.5, 1), xycoords=("data", "axes fraction"), xytext=(6, -4),
                    textcoords="offset points", va="top", fontsize=9.5, color=INK2)
        ax.set_xlabel(f"Months since {spec['event']:%b %Y}, the first full month at the new price",
                      color=INK2, fontsize=9.5)
    dma = did_value(did, "baseline", "post_dma")
    t = did_value(did, "baseline", "post_dma_test")
    allpf = did_value(did, "baseline", "post_all")
    axes[0].set_ylabel("PF visits vs. competitors", color=INK2, fontsize=11)
    fig.suptitle("Planet Fitness foot traffic relative to competitor gyms, by when the price went up",
                 x=0.04, ha="left", fontsize=14, color=INK, fontweight="bold")
    fig.text(0.04, 0.905,
             f"All PF clubs: {allpf.pct:+.1f}% ({allpf.pct_lo:+.1f} to {allpf.pct_hi:+.1f})  ·  NYC DMA test window "
             f"Jan–Jun 2024 (only the Classic price had changed): {t.pct:+.1f}% ({t.pct_lo:+.1f} to {t.pct_hi:+.1f})  ·  "
             f"{int(dma.n_pf_clubs)} PF vs {int(dma.n_control_clubs)} competitor clubs\n"
             "Each point: PF vs. competitors, compared with the same calendar month before the change. "
             "Points left of 0 are placebo checks; shaded = transition month(s).\n"
             "Club, month and chain × calendar-month FE; 95% CI clustered by club.",
             fontsize=9, color=INK2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.84))
    fig.savefig(out / "b_event_study.png")
    plt.close(fig)


def plot_robust(es: pd.DataFrame, out: Path, post: int):
    specs = list(es["spec"].unique())
    fig, axes = plt.subplots(len(COHORTS), len(specs), figsize=(3.6 * len(specs), 3.4 * len(COHORTS)), dpi=200,
                             sharey=True, squeeze=False)
    for i, (c, spec) in enumerate(COHORTS.items()):
        for j, s in enumerate(specs):
            ax = axes[i, j]
            es_panel(ax, es[(es["spec"] == s) & (es["cohort"] == c)], post, c)
            ax.set_title(f"{spec['label']} · {s}", loc="left", fontsize=10, color=INK)
    fig.suptitle("Event study robustness: PF visits vs. competitors (%, 95% CI), by cohort", x=0.02, ha="left",
                 fontsize=13, color=INK, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "b_event_study_robust.png")
    plt.close(fig)


def balanced(d: pd.DataFrame) -> pd.DataFrame:
    T = d["month"].nunique()
    bal = d[d.groupby("club_id")["month"].transform("nunique") == T]
    return bal if bal["pf"].nunique() == 2 else d


def plot_trends(d: pd.DataFrame, out: Path):
    """Mean log visits by group and region, indexed to the 2023 average = 100; balanced panel."""
    s = balanced(d)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), dpi=200, sharey=True)
    for ax, (c, spec) in zip(axes, COHORTS.items()):
        r = s[s["region"] == c]
        g = r.assign(group=np.where(r["pf"] == 1, "Planet Fitness", "Competitors")) \
             .groupby(["group", "month"])["logv"].mean().unstack(0)
        idx = 100 * np.exp(g - g[g.index.year == 2023].mean())
        last = idx.iloc[-1]
        sep = 0 if abs(last["Planet Fitness"] - last["Competitors"]) > 4 else 6   # keep end labels apart
        for col, color in (("Planet Fitness", PF_COLOR), ("Competitors", COMP_COLOR)):
            ax.plot(idx.index, idx[col], color=color, linewidth=2, label=col)
            dy = sep if last[col] >= last.drop(col).iloc[0] else -sep
            ax.annotate(col, xy=(idx.index[-1], last[col]), xytext=(6, dy), textcoords="offset points",
                        va="center", fontsize=9.5, color=INK)
        ax.axhline(100, color=RULE, linewidth=0.8)
        if spec["announce"] is not None:
            ax.axvspan(spec["announce"], spec["price_date"], color=RULE, alpha=0.45, linewidth=0)
        ax.axvline(spec["price_date"], color=INK2, linewidth=1, linestyle="--")
        ax.annotate(spec["price_text"], xy=(spec["price_date"], 1), xycoords=("data", "axes fraction"),
                    xytext=(6, -4), textcoords="offset points", va="top", fontsize=9.5, color=INK2)
        n_pf, n_c = r.loc[r.pf == 1, "club_id"].nunique(), r.loc[r.pf == 0, "club_id"].nunique()
        ax.set_title(f"{spec['label']} ({n_pf} PF, {n_c} competitor clubs)", loc="left", fontsize=11, color=INK)
        style(ax)
        ax.set_xlim(right=idx.index[-1] + pd.Timedelta(days=110))
        ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %Y"))
    axes[0].set_ylabel("Visits index (2023 average = 100)", color=INK2, fontsize=11)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, frameon=False, loc="upper right", ncol=2, fontsize=10, bbox_to_anchor=(0.99, 0.985))
    fig.suptitle("Monthly visits: Planet Fitness vs. competitor gyms, CT + NY", x=0.04, ha="left",
                 fontsize=14, color=INK, fontweight="bold")
    fig.text(0.04, 0.905, f"Geometric mean across clubs open all {d['month'].nunique()} months. PF's own seasonal "
             "cycle (Jan and summer peaks, fall trough) is why every regression has chain × calendar-month FE.",
             fontsize=9.5, color=INK2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(out / "b_trends.png")
    plt.close(fig)


def plot_yoy_gap(d: pd.DataFrame, out: Path):
    """Slide-4 view without the seasonal noise: PF's year-over-year visit growth minus competitors' in the same
    region, clubs open every month (fixed composition). A flat line through the change = no break."""
    s = balanced(d)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.6), dpi=200, sharey=True)
    for ax, (c, spec) in zip(axes, COHORTS.items()):
        r = s[s["region"] == c]
        g = r.groupby(["pf", "month"])["logv"].mean().unstack(0).asfreq("MS")
        yoy = pct((g[1] - g[0]) - (g[1] - g[0]).shift(12)).dropna()
        pd_ = spec["price_date"]
        post = yoy.index >= spec["event"]
        ax.bar(yoy.index + pd.Timedelta(days=15), yoy, width=22, color=np.where(post, PF_COLOR, "#9db9d9"),
               linewidth=0)
        ax.axhline(0, color=INK2, linewidth=0.8)
        if spec["announce"] is not None:
            ax.axvspan(spec["announce"], pd_, color=RULE, alpha=0.45, linewidth=0)
        ax.axvline(pd_, color=INK2, linewidth=1, linestyle="--")
        ax.annotate(spec["price_text"], xy=(pd_, 1), xycoords=("data", "axes fraction"), xytext=(6, -4),
                    textcoords="offset points", va="top", fontsize=9.5, color=INK2)
        pre = yoy[yoy.index < spec["event"] + pd.DateOffset(months=min(spec["transition"]))]
        y1 = yoy[post & (yoy.index < spec["event"] + pd.DateOffset(years=1))]
        n_pf, n_c = r.loc[r.pf == 1, "club_id"].nunique(), r.loc[r.pf == 0, "club_id"].nunique()
        pre_txt = f"before {pre.mean():+.1f} pp  ·  " if len(pre) else ""
        ax.set_title(f"{spec['label']} ({n_pf} PF, {n_c} competitor clubs)\n"
                     f"Average gap: {pre_txt}first year at the new price {y1.mean():+.1f} pp",
                     loc="left", fontsize=10, color=INK)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
        style(ax)
        ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=(1, 7)))
        ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b %Y"))
    axes[0].set_ylabel("PF YoY growth minus competitors' YoY growth", color=INK2, fontsize=11)
    fig.suptitle("No break in Planet Fitness's growth vs. competitors at either price change", x=0.04, ha="left",
                 fontsize=14, color=INK, fontweight="bold")
    fig.text(0.04, 0.905, "Each bar: PF's visits vs. year-earlier minus competitors' in the same region. Data start "
             "Feb 2023, so year-over-year bars start Feb 2024 (NYC DMA: already at $14.99, so its first year of\n"
             "bars is the before/after comparison); darker = at the new price.",
             fontsize=9.5, color=INK2, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(out / "b_yoy_gap.png")
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default="data/clean/visits_club_month.parquet")
    ap.add_argument("--week", default="data/clean/visits_club_week.parquet")
    ap.add_argument("--out", default="_out")
    ap.add_argument("--post", type=int, default=24, help="bin event time at >= +post")
    ap.add_argument("--drop", help="CSV of club_id to drop (rows with keep == False if it has a keep column)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    d = load_month(Path(a.month))
    w = load_week(Path(a.week), d)
    if a.drop:
        x = pd.read_csv(a.drop)
        ids = set(x.loc[~x["keep"].astype(bool) if "keep" in x else slice(None), "club_id"].astype(str))
        print(f"--drop: {d[d.club_id.astype(str).isin(ids)].club_id.nunique()} of {len(ids)} listed clubs are in the panel, dropped")
        d = d[~d.club_id.astype(str).isin(ids)]
        w = w[~w.club_id.astype(str).isin(ids)] if w is not None else None
    print(f"{len(d):,} club-months, {d.club_id.nunique():,} clubs ({d[d.pf == 1].club_id.nunique()} PF: "
          f"{d[d.cohort == 'dma'].club_id.nunique()} NYC DMA, {d[d.cohort == 'rest'].club_id.nunique()} rest), "
          f"{d.month.min():%Y-%m} .. {d.month.max():%Y-%m}")
    did, es = estimate(d, w, a.post)
    keep = ["spec", "term", "coef", "se", "p", "pct", "pct_lo", "pct_hi", "n_obs", "n_clubs",
            "n_pf_clubs", "n_control_clubs", "n_periods", "n_treat_obs", "fe"]
    did[keep].to_csv(out / "b_did_table.csv", index=False, float_format="%.5g")
    es[["spec", "cohort", "event_time", "coef", "se", "pct", "pct_lo", "pct_hi", "n_obs", "n_clubs", "n_treat_obs"]] \
        .to_csv(out / "b_event_study_coefs.csv", index=False, float_format="%.5g")
    plot_event_study(es, did, out, a.post)
    plot_robust(es, out, a.post)
    plot_trends(d, out)
    plot_yoy_gap(d, out)
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(did[["spec", "term", "coef", "se", "pct", "pct_lo", "pct_hi", "n_obs", "n_pf_clubs",
                   "n_control_clubs"]].round(4).to_string(index=False))
        lead = es[(es.spec == "baseline") & (es.event_time < 0)]
        print("\nbaseline leads / transition months:\n",
              lead[["cohort", "event_time", "pct", "pct_lo", "pct_hi"]].round(2).to_string(index=False))
    print(f"wrote {out}/b_event_study.png, b_event_study_robust.png, b_trends.png, b_yoy_gap.png, b_did_table.csv, "
          "b_event_study_coefs.csv")


if __name__ == "__main__":
    main()
