# Role D plan: merged panel + demand model (Holly)

Branch `holly-model`. Folder `partD_model/` (`src/`, `_out/`, `tests/`), its own `pyproject.toml` (uv, like Part C;
`[tool.uv] link-mode = "copy"` because the repo sits in OneDrive). Main output: `data/clean/estimation_panel.parquet`.

## Where things stand (Sat Dec 12)

- All inputs are on `main`: Coley's visits (B), Mo's prices, factors and counts (A), Izzy's market files (C).
- **The merged dataset was due Thu Dec 10, 9pm, and is the critical path.** Mo's instrument check (issue #5) runs on
  it, and Mo's slide 3 is waiting to confirm the market definition.
- Remaining deadlines: charts + tables to Elena **Sun Dec 13, 9pm**; slides 7-8 **Mon Dec 14, noon**; dry run Mon
  7pm; present Tue Dec 15, 10:05am.
- **Done Dec 12:** `estimation_panel.parquet` built and tested (`HANDOFF_D.md`): 7,792 rows = 51 markets x 13 brands
  x 44 months. Found and removed 62 duplicate Advan POIs; with them gone, every market has a positive outside share.

## Deliverables

### 1. `estimation_panel.parquet` -> everyone (today, Sat Dec 12)
`src/d1_build_panel.py`, following the handoff notes exactly:
1. Visits, `full_month == True` only.
2. Merge prices at club-month level on `brand, county_fips, month` (`validate="m:1"`, assert no missing price).
3. Members = visits / `visits_per_member` for the club's nest and year (`row == "year"`).
4. Aggregate to **market = `county_fips_pr`** x brand x month: sum members and visits, visit-weighted mean
   `base_price`, number of clubs, PF Black Card price kept as `upper_price`.
5. Merge `market_county_month` (`m:1`) and `gym_counts_brand_month` (`1:1`); build `n_rival_same_nest` with
   Izzy's code.
6. Shares: `share = members / adult_pop`, `s0 = 1 - sum(share)`, `within_nest_share`, and
   `y = ln(share) - ln(s0)`.
7. Flags for robustness: `low_conf_price` (any club-month with `confidence == "low"`), `nyc_dma`, `pf_post`
   (DMA from Jan 2024, rest from Jul 2024, same timing as Part B).
8. Log row counts after every merge to `_out/d1_build_log.txt`.

Tests (`tests/test_d1_build_panel.py`): one row per market x brand x month; shares in (0,1); `s0 > 0` in every
market-month; within-nest shares sum to 1; total members equal the club-level sum; PF price = 10 / 14.99 / 15 in
the right months and regions.

Then: README row, PR into `main`, and a ping to Mo that #5 can start.

### 2. Simulation check (Sat night / Sun morning)
`src/d2_sim_check.py`: simulate markets with known alpha and sigma and a rival-count instrument, then check the
estimator recovers them (OLS biased, 2SLS close). Reuses the Class 19 code (`03_within_group_share_endogeneity.py`).

### 3. Estimation (Sun Dec 13)
`src/d3_estimate.py`, Berry inversion, linear IV with fixed effects (pyfixest, which Coley already cross-checked):

```
ln(s_jmt) - ln(s_0mt) = -alpha * price_jmt + sigma * ln(s_jmt|g) + beta * ln(n_clubs_jmt) + FE + xi_jmt
```

| Column | Spec |
|---|---|
| 1 | Logit, OLS |
| 2 | Logit, brand + month FE |
| 3 | Nested logit, OLS (sigma biased up) |
| 4 | **Nested logit, 2SLS: `ln(s_j|g)` instrumented by `n_rival_same_nest`** (main) |
| 5 | (4) + brand x calendar-month FE (PF's seasonality, Coley's finding) |
| 6 | (4) + market FE |

- Report first-stage F for every IV column (Mo's #5 runs the same specs).
- **Price:** brand FE leave only within-brand changes (mostly PF's $10 -> $14.99/$15, plus dated competitor
  changes). Those are set nationally or by DMA, not in response to county demand shocks, so price is treated as
  exogenous given the FE. With brand FE the "PF x post" instrument equals price itself, so IV = OLS there (Mo's
  warning). Say this plainly on slide 7.
- Robustness (backup slide only): drop low-confidence prices; factors x0.5 / x2; Crunch and Retro moved to premium
  (the $24 cutoff); plan chains only.
- Fallback (from the plan): if sigma isn't in [0, 1) or the first stage is weak by Sun midday, present plain logit
  and show the weak first stage as a result.

### 4. Elasticities and diversion (Sun Dec 13)
`src/d4_diversion.py`: own-price elasticities by brand, and **diversion ratios from Planet Fitness**: of members
PF loses when it raises its price, the share going to other budget chains, premium chains, and no gym. Shown for a
median market and New Haven (South Central CT planning region). Chart `_out/d4_diversion.png` (house style).

### 5. Slides 7-8 -> Elena (Mon Dec 14, noon)
- Slide 7: model setup (market, nests with the $25 rule, outside option, instruments, the visits-to-members step).
- Slide 8: estimates table (cols 2, 4, 5) + diversion chart, with the takeaway in the title.
- 2-3 lines for Izzy's slide 9 ("How we used AI": D).

## Problems found in the prototype (decide before estimating)

1. **Inside shares are high in the NYC suburbs** (after removing duplicate POIs: mean 22% of adults, but 55-67%
   in Nassau, Suffolk, Staten Island, Manhattan and Orange County; max 87%). Big suburban clubs get 2-4x the
   median club's Advan visits, and some sit in malls. **Plan:** main spec with market = adults (`y`), the same with
   2 x adults (`y_2x`), and one with market x month FE (absorbs ln(s0), so market size drops out).
2. **Price variation is thin.** Within brand, PF's price varies by $2.37 on average (std); Retro and Anytime never
   change. Alpha will come almost entirely from PF, and Coley's DiD already shows ~0 effect in the NYC DMA, so
   **expect a small alpha and near-zero elasticities.** That matches slides 4-5 and is a finding, not a bug, but
   the elasticity should be presented with the grandfathering caveat (only new members paid more).
3. **20% of rows are the only brand in their nest in that market**, so `ln(s_j|g) = 0` there. Fine for the
   estimator, but those rows don't help identify sigma.
4. **Own club count drives shares mechanically** (more clubs = more visits), so `ln(n_clubs)` goes in as a control.

## Not doing
Random-coefficients (BLP), supply side / optimal price, consumer surplus (all cut in the plan).

## Git note
Mo's and Izzy's folders are named `aux`, a reserved name on Windows, so they can't be checked out on Holly's laptop.
The local clone uses a sparse checkout that skips them (`partA_prices/aux/`, `partB_visits/aux/`,
`partC_markets/aux/`); Part D doesn't need them. Part D uses no folder named `aux`.
