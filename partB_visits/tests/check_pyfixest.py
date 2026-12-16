"""Cross-check b4's FE-OLS + clustered SEs against pyfixest on the simulated panel.

Usage: python tests/check_pyfixest.py   (needs pyfixest; run tests/sim_event_study.py first)
"""
import sys
from pathlib import Path

import pandas as pd
import pyfixest as pf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import b4_event_study as b4  # noqa: E402

d = b4.load_month(ROOT / "tests/sim_out/visits_club_month.parquet")
es_cols = b4.add_es_dummies(d, 24)
S = b4.SEASON
nd = d[~d.transition]
es_cols = [c for c in es_cols if d[c].any()]
samples = {name: s for name, s, _, _ in b4.monthly_samples(d)}
cm, rg = samples["county x month FE"], samples["region-specific month FE + seasonality"]
cases = [
    ("DiD club+month (naive)", nd, b4.POOLED, ["club_id", "month"]),
    ("DiD club+month+brand_moy", nd, b4.POOLED, ["club_id", "month", S]),
    ("DiD year split", nd, b4.SPLIT, ["club_id", "month", S]),
    ("DiD DMA test window", nd, b4.TEST, ["club_id", "month", S]),
    ("DiD club+county_month+brand_moy", cm[~cm.transition], b4.POOLED, ["club_id", "county_month", S]),
    ("DiD region month + region season", rg[~rg.transition], b4.POOLED, ["club_id", "region_month", "season_r"]),
    ("event study (2 cohorts)", d, es_cols, ["club_id", "month", S]),
]
rows = []
for name, s, x, fes in cases:
    ours = b4.feols(s, "logv", x, fes).set_index("term")
    safe = {c: c.replace("-", "m") for c in x}  # formula-safe names (es_dma_-4 -> es_dma_m4)
    s = s.assign(month=s["month"].astype(str)).rename(columns=safe)
    fit = pf.feols(f"logv ~ {' + '.join(safe.values())} | {' + '.join(fes)}", data=s, vcov={"CRV1": "club_id"})
    theirs = pd.DataFrame({"coef": fit.coef(), "se": fit.se()}).rename(index={v: k for k, v in safe.items()})
    m = ours[["coef", "se"]].join(theirs, rsuffix="_pyfixest")
    if name == "DiD club+month+brand_moy":   # weighted all-PF average: same as pyfixest's own linear combination
        r = b4.feols(nd, "logv", x, fes)
        mine = b4.lincom(r, b4.POOLED, "post_all").iloc[0]
        w = r.set_index("term")["n_treat_obs"]
        w = w / w.sum()
        V = fit._vcov
        theirs_se = (w.to_numpy() @ V @ w.to_numpy()) ** 0.5
        print(f"all-PF average: coef {mine.coef:.6f} vs {(w * fit.coef().to_numpy()).sum():.6f}; "
              f"se {mine.se:.6f} vs {theirs_se:.6f}")
    rows.append({"case": name, "max_abs_coef_diff": (m.coef - m.coef_pyfixest).abs().max(),
                 "max_se_ratio_dev": (m.se / m.se_pyfixest - 1).abs().max(), "n_terms": len(m)})
print(pd.DataFrame(rows).to_string(index=False))
