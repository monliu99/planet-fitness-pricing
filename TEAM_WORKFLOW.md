# ESAI Final Project: Planet Fitness Pricing

- `project_idea.md`: the question and data sources
- `project_plan.md`: scope, roles, model decisions
- `TIMELINE.md`: who hands over what, to whom, and when

## Data files (`data/clean/`)

| File | One row per | Made by | Read first |
|---|---|---|---|
| `visits_club_month.parquet` | club x month: Advan visits for 766 clubs of 13 brands, Jan 2023 - Oct 2026 (keep `full_month == True`) | Coley (B) | `partB_visits/_out/b_go_no_go.md` |
| `visits_club_week.parquet` | club x week, same clubs | Coley (B) | same |
| `fitness_pois_ct_ny.parquet` | gym location in CT + NY, including independents (10,920) | Coley (B) | same |
| `prices_chain_month.parquet` | brand x county x month: base price, nest, top tier, promos, source URL | Mo (A) | `partA_prices/HANDOFF_A.md` |
| `visits_to_members.csv` | nest x year: Advan visits per member (members = visits / factor) | Mo (A) | same |
| `chain_counts.csv` | filing date: Planet Fitness and Life Time members and clubs (SEC) | Mo (A) | same |
| `pf_black_card_share.csv` | filing date: Planet Fitness Black Card share of members | Mo (A) | same |
| `market_county_month.parquet` | county x month (71 counties, CT planning regions; 44 full months): adult population, median income (ACS), gym counts by nest and incl. independents. **Join on `county_fips_pr`** | Izzy (C) | `partC_markets/HANDOFF_C.md` |
| `gym_counts_brand_month.parquet` | county x month x chain: open clubs (for rival counts) | Izzy (C) | same |
| `estimation_panel.parquet` | market (`county_fips_pr`) x brand x month (7,792 rows; 51 markets, 13 brands, 44 full months): members, shares, within-nest shares, logit dependent variable, price, instruments, market data. Duplicate Advan POIs removed | Holly (D) | `partD_model/HANDOFF_D.md` |

- **Join keys:** `brand`, `county_fips`, `month` (a `datetime.date`, first of the month). `county_fips` uses CT's old
  counties, as Advan does; Coley's files also have `county_fips_pr` (CT planning regions) for 2022+ Census data.
- **Merge prices onto visits per club-month first**, then aggregate. Two CT planning regions straddle the New York
  DMA, where Planet Fitness prices differed from Jan to Jun 2024.
- **Adding a file?** Add its row here in the same pull request.
- **Rerun:** Python 3.11+ with pandas, pyarrow and pytest, from the repo root:
  `python partA_prices/src/a1_build_prices.py`, `python partA_prices/src/a2_visit_factors.py`,
  `pytest partA_prices/tests`; the instrument check uses Holly's environment:
  `uv run --project partD_model python partA_prices/src/a3_first_stage.py`. Part B needs the licensed Advan pull on the cluster (`partB_visits/APPROACH_partB.md`).

## How we work: your own branch, never `main`

1. **Work on your own branch.** Name it `yourname-task`: `mo-prices`, `coley-visits`, `izzy-markets`, `holly-model`, `elena-deck`.
2. **Never commit or push to `main`.** All changes reach `main` through a pull request.
3. **Open a pull request when your handover is ready.** The person receiving it (see `TIMELINE.md`) reviews and merges it.
4. **Start each work session from the latest `main`** so you have everyone's merged work.
5. **Only edit your own files.** This avoids merge conflicts. If you need a change in someone else's file, ask them.
6. **No raw data in GitHub.** Commit only cleaned, small files to `data/clean/`. Never commit the raw Advan data (license, and GitHub rejects files over 100 MB).

```bash
# once, to start your branch
git switch main && git pull
git switch -c mo-prices

# each work session
git switch main && git pull
git switch mo-prices && git merge main

# save and share your work
git add <your files>
git commit -m "Add price file"
git push -u origin mo-prices
# then open a pull request on GitHub: base main <- your branch
```
