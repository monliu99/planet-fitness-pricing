"""Part D, step 3: logit and nested logit demand on the estimation panel.

    y = ln(s_j) - ln(s_0) = -alpha * price + sigma * ln(s_j|g) + beta * ln(clubs) + FE + xi

ln(s_j|g) is endogenous (xi raises both sides); instrument: other brands' clubs in the same nest and market.
Price is treated as exogenous given brand FE: its within-brand variation is PF's national / NYC DMA change and dated
chain-wide competitor changes, set above the county level. SEs clustered by market (county_fips_pr).

Run from the repo root: uv run --project partD_model partD_model/src/d3_estimate.py
Outputs: partD_model/_out/d3_estimates.csv, d3_estimates.md
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from d_iv import fit  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "partD_model" / "_out"
PANEL = ROOT / "data" / "clean" / "estimation_panel.parquet"

IV = dict(endog=["ln_s_jg"], instruments=["n_rival_same_nest"])
NL_OLS = dict(extra_exog=["ln_s_jg"])

# (column id, label, model, y, fixed effects, sample filter, kwargs)
SPECS = [
    ("1", "Logit, OLS, no FE", "logit", "y", [], None, {}),
    ("2", "Logit, OLS, brand + month FE", "logit", "y", ["brand", "month"], None, {}),
    ("3", "Nested logit, OLS, brand + month FE", "nested", "y", ["brand", "month"], None, NL_OLS),
    ("4", "Nested logit, 2SLS, brand + month FE (main)", "nested", "y", ["brand", "month"], None, IV),
    ("5", "(4) + brand x calendar-month FE (PF seasonality)", "nested", "y",
     ["brand_calmonth", "month"], None, IV),
    ("6", "(4) with market x month FE (market size drops out)", "nested", "y",
     ["brand", "market_month"], None, IV),
    ("7", "(4) with brand x market FE", "nested", "y", ["brand_market", "month"], None, IV),
    # Price identified only from PF's NYC DMA timing and state-specific price changes (brand-wide demand trends and
    # brand-market levels absorbed): the cleanest test of price sensitivity, like Part B's DiD
    ("8", "Logit, brand x month + brand x market FE (price: DiD-style)", "logit", "y",
     ["brand_month", "brand_market"], None, {}),
    ("9", "(8) + market x month FE", "logit", "y", ["brand_month", "brand_market", "market_month"], None, {}),
    ("R1", "(5), market size = 2 x adults", "nested", "y_2x", ["brand_calmonth", "month"], None, IV),
    ("R2", "(5), no low-confidence prices", "nested", "y", ["brand_calmonth", "month"],
     lambda d: d[~d["low_conf_price"]], IV),
    ("R3", "(5), plan's 8 chains only", "nested", "y", ["brand_calmonth", "month"],
     lambda d: d[d["brand"].isin(PLAN_CHAINS)], IV),
    ("R4", "(5), price = PF Black Card-weighted average", "nested", "y", ["brand_calmonth", "month"], None,
     dict(IV, price_col="price_bc")),
]
PLAN_CHAINS = ["Planet Fitness", "Crunch", "Blink", "Anytime", "LA Fitness", "Life Time", "Equinox", "Orangetheory"]


def load() -> pd.DataFrame:
    d = pd.read_parquet(PANEL)
    d["calmonth"] = pd.to_datetime(d["month"]).dt.month
    d["brand_calmonth"] = d["brand"] + "_" + d["calmonth"].astype(str)
    d["market_month"] = d["county_fips_pr"] + "_" + d["month"].astype(str)
    d["brand_market"] = d["brand"] + "_" + d["county_fips_pr"]
    d["brand_month"] = d["brand"] + "_" + d["month"].astype(str)
    # Average price per PF member: Classic (new-member list price) and Black Card weighted by the Black Card share
    bc = pd.read_csv(ROOT / "data" / "clean" / "pf_black_card_share.csv")
    d["price_bc"] = d["price"]
    pf = d["brand"].eq("Planet Fitness") & d["upper_price"].notna()
    share = bc_share_by_month(bc, d.loc[pf, "month"])
    d.loc[pf, "price_bc"] = (1 - share) * d.loc[pf, "price"] + share * d.loc[pf, "upper_price"]
    # Reflected in the panel's low_conf flags: 0 rows here should have a missing y
    assert d["y"].notna().all()
    return d


def bc_share_by_month(bc: pd.DataFrame, months: pd.Series) -> np.ndarray:
    """Black Card share of PF members, interpolated between filing dates."""
    date_col = next(c for c in bc.columns if "date" in c.lower() or "period" in c.lower())
    share_col = next(c for c in bc.columns if "share" in c.lower())
    b = bc[[date_col, share_col]].dropna()
    x = pd.to_datetime(b[date_col]).map(pd.Timestamp.toordinal).to_numpy()
    s = b[share_col].to_numpy(dtype=float)
    s = s / 100 if s.max() > 1 else s
    order = np.argsort(x)
    t = pd.to_datetime(months).map(pd.Timestamp.toordinal).to_numpy()
    return np.interp(t, x[order], s[order])


def run(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col, label, model, y, fe, sample, kw in SPECS:
        data = sample(d) if sample else d
        kw = dict(kw)
        price_col = kw.pop("price_col", "price")
        extra = kw.pop("extra_exog", [])
        exog = [price_col, "ln_n_clubs"] + extra
        f = fit(data, y, exog, kw.get("endog"), kw.get("instruments"), fe=fe, cluster="county_fips_pr")
        t = f.table().rename(index={price_col: "price"})
        r = {"col": col, "label": label, "model": model, "n": f.n, "markets": f.n_clusters,
             "alpha": -t.loc["price", "coef"], "alpha_se": t.loc["price", "se"],
             "beta_clubs": t.loc["ln_n_clubs", "coef"], "beta_clubs_se": t.loc["ln_n_clubs", "se"],
             "first_stage_f": f.first_stage_f}
        if "ln_s_jg" in t.index:
            r["sigma"], r["sigma_se"] = t.loc["ln_s_jg", "coef"], t.loc["ln_s_jg", "se"]
        if f.first_stage_coef:
            r["fs_coef"], r["fs_se"] = f.first_stage_coef["n_rival_same_nest"]
        rows.append(r)
        print(f"{col:>3} {label:<55} alpha {r['alpha']:+.4f} ({r['alpha_se']:.4f})  "
              f"sigma {r.get('sigma', np.nan):+.3f} ({r.get('sigma_se', np.nan):.3f})  "
              f"F {r['first_stage_f'] if r['first_stage_f'] is not None else float('nan'):.1f}")
    return pd.DataFrame(rows)


def fmt(v, se, nd=4):
    if pd.isna(v):
        return ""
    stars = "***" if abs(v / se) > 2.576 else "**" if abs(v / se) > 1.96 else "*" if abs(v / se) > 1.645 else ""
    return f"{v:.{nd}f}{stars} ({se:.{nd}f})"


def write_md(res: pd.DataFrame) -> None:
    lines = ["# Part D: logit and nested logit estimates", "",
             "Built by `partD_model/src/d3_estimate.py` on `data/clean/estimation_panel.parquet`. "
             "y = ln(s_j) - ln(s_0) = -alpha price + sigma ln(s_j|g) + beta ln(clubs) + FE. "
             "Instrument for ln(s_j|g): other brands' clubs in the same nest and market. "
             "SEs clustered by market (county_fips_pr). * 10%, ** 5%, *** 1%.", "",
             "| Col | Specification | alpha (per $) | sigma | beta ln(clubs) | First-stage F | N |",
             "|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        f = f"{r.first_stage_f:.1f}" if pd.notna(r.first_stage_f) else ""
        lines.append(f"| {r.col} | {r.label} | {fmt(r.alpha, r.alpha_se)} | "
                     f"{fmt(getattr(r, 'sigma', np.nan), getattr(r, 'sigma_se', np.nan), 3)} | "
                     f"{fmt(r.beta_clubs, r.beta_clubs_se, 3)} | {f} | {r.n:,} |")
    lines.append("")
    (OUT / "d3_estimates.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    d = load()
    res = run(d)
    OUT.mkdir(exist_ok=True)
    res.to_csv(OUT / "d3_estimates.csv", index=False)
    write_md(res)


if __name__ == "__main__":
    main()
