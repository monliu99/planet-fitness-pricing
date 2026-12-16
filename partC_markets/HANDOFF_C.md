# Role C handoff to Holly (D): markets (county x month)

Both files are in `data/clean/`. Rebuild from the repo root (uv installs Python 3.12 and the packages on first
run; **no Census API key needed**, it reads the Census Bureau's bulk files):

```bash
uv run --project partC_markets partC_markets/src/c1_download_acs.py    # ACS + county shapes -> partC_markets/aux/
uv run --project partC_markets partC_markets/src/c2_build_markets.py   # -> data/clean/ + _out/c2_market_summary.md
uv run --project partC_markets pytest partC_markets/tests
```

## Market = county by `county_fips_pr` (not `county_fips`)

ACS 2022+ reports Connecticut by its 9 planning regions (09110-09190), not the 8 old counties Advan uses, and the
two don't nest (Fairfield County's towns fall in 3 planning regions). Coley's files already give every club both
codes, so the market key is **`county_fips_pr`**: CT planning regions, and the usual county code in NY.

Merge prices at the club-month level first (Mo's note in `partA_prices/HANDOFF_A.md`), aggregate to
`county_fips_pr x brand x month`, then add the market file:

```python
market = pd.read_parquet("data/clean/market_county_month.parquet")
brands = pd.read_parquet("data/clean/gym_counts_brand_month.parquet")

panel = panel.merge(market, on=["county_fips_pr", "month"], how="left", validate="m:1")
panel = panel.merge(brands[["county_fips_pr", "month", "brand", "n_clubs"]],
                    on=["county_fips_pr", "month", "brand"], how="left", validate="1:1")

# Rival clubs in the same nest (the plan's instrument for the within-nest share): same-nest clubs minus own clubs
panel["n_rival_same_nest"] = np.where(panel["nest"] == "budget", panel["n_budget_clubs"],
                                      panel["n_premium_clubs"]) - panel["n_clubs"].fillna(0)
```

Two CT planning regions straddle the NYC DMA: Naugatuck Valley (09140, 19% of its gyms inside) and Western CT
(09190, 97%). `share_nyc_dma` records this; PF's DMA price is handled by the club-level price merge.

## 1. `market_county_month.parquet`: one row per county x month

71 counties (9 CT planning regions + 62 NY counties) x 44 full months (Feb 2023 - Sep 2026) = 3,124 rows. Every
county is included, even with no chain clubs (51 counties have a chain club; 46 have a PF club).

| Column | Meaning |
|---|---|
| `county_fips_pr`, `county_name`, `state` | Market. Same codes as Coley's `county_fips_pr` |
| `month` | `datetime.date`, first of month (same type as the other files) |
| `share_nyc_dma` | Share of the county's gyms inside the NYC DMA: 1 or 0, except 09140 and 09190 |
| `acs_year` | ACS 5-year vintage used: 2023 (2019-23) for 2023 months, 2024 (2020-24) from 2024 on |
| `adult_pop` | Population 18+ (ACS B01001). Market size for the outside option |
| `median_income`, `median_income_moe` | Median household income and its 90% margin of error (ACS B19013), dollars |
| `n_pf_clubs` | Planet Fitness clubs open that month |
| `n_budget_clubs`, `n_premium_clubs` | Chain clubs open, by nest (budget includes PF). Nests from Mo's price file |
| `n_chain_clubs` | All 13 chains' clubs open (= budget + premium) |
| `n_other_gyms` | Other gyms open: independents and unnamed fitness POIs |
| `n_all_gyms` | Every gym open (= chain + other) |

## 2. `gym_counts_brand_month.parquet`: one row per county x month x chain with an open club

| Column | Meaning |
|---|---|
| `county_fips_pr`, `month`, `brand`, `nest` | Brand labels exactly as Coley's and Mo's files |
| `n_clubs` | That chain's clubs open in the county that month (sums to `n_chain_clubs`) |

## 3. Team choices: change one, rerun, and both files update

At the top of `partC_markets/src/c2_build_markets.py`:

| Setting | Default | Example change |
|---|---|---|
| `NEST_OVERRIDES` | `{}`: nests from Mo's file (budget: Blink, Crunch, Edge, PF, Retro) | `{"Crunch": "premium"}` |
| `NON_MODEL_BRANDS` | `[]`: all 13 chains counted as chains | The 5 chains outside the plan, so they count as "other" |
| `GYM_NAICS` | Fitness centers + sports instruction | `("713940",)` to drop the 16 instruction POIs |
| `FIXED_ACS_YEAR` | `None`: vintage by calendar year | `2024`: one vintage for every month |

## 4. How the counts are built, and caveats

- **Open in a month:** Advan saw the gym in a week starting on or before the month's last day and again in a week
  starting on or after its first day (`first_week`, `last_week` in Coley's POI file). Check against Coley's visits
  file: 100% of chain club-months with visits are counted as open; 0.4% are counted as open without a full-month
  visits row (short gaps).
- **"Other" gyms** (~10,000) include ~4,700 unnamed "fitness and recreational sports centers" (Coley's caveat 5),
  so they are a measure of how crowded a market is, not of named rivals. Their count barely moves over time.
- **Dropped:** 8 POIs with a missing or out-of-state county (Coley's notes).
- **ACS is a 5-year average** and median income can't be summed across counties. The 2025 5-year vintage isn't
  out yet; rerunning `c1` after it is released would switch 2025-26 months to it (set `FIXED_ACS_YEAR` to avoid).
- Summary with totals by month and the settings in effect: `partC_markets/_out/c2_market_summary.md`.

## Other Part C files

- `partC_markets/src/c3_heterogeneity.py` (slide 6): PF's price effect split by market income and budget
  competition, reusing Coley's event-study code. Run it with
  `uv run --project partC_markets partC_markets/src/c3_heterogeneity.py`. Results are in
  `partC_markets/_out/c3_summary.md`, `c3_heterogeneity_table.csv` and `c3_heterogeneity.png`; the slide draft is
  `partC_markets/_out/C_slides_6_9_draft.md`.
  - Includes a check without the 62 duplicate Advan clubs Holly found (her list; a copy is in
    `partC_markets/aux/d1_duplicate_clubs_from_D.csv` until her PR is on `main`, and the script stops if the two
    differ). Set `DROP_DUPLICATES = True` at the top to drop them everywhere, if slide 5 moves to that sample.
  - The chart is in the team deck's style (Coley's purple, Calibri), sized for slide 6.
- `partC_markets/src/c4_slides.py`: builds `partC_markets/_out/C_slides_6_9.pptx` (slide 6, a backup table and
  slide 9, with speaker notes) on `partC_markets/aux/coley_style_template.pptx`, which is Coley's
  `B_slides_4_5.pptx` with his slides removed (theme, Calibri and his layout only). Every color is a theme color,
  and the slide 6 and backup numbers are read from `c3`'s table, so rerun `c3` then `c4` after any data change.
  Close PowerPoint before committing so its `~$` lock file isn't picked up.

- `partC_markets/aux/acs_county_year.parquet`: the ACS numbers by county and vintage (input to `c2`).
- `partC_markets/aux/counties_ct_ny.parquet`: county and planning-region shapes (GeoParquet) for maps.
