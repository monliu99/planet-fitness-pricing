# Role D handoff: `estimation_panel.parquet` (merged dataset)

One row per **market x brand x month**, where market = `county_fips_pr` (CT planning region, NY county).
7,792 rows: 51 markets with a chain club, 13 brands, 44 full months (Feb 2023 - Sep 2026). Rebuild and test from
the repo root:

```bash
uv run --project partD_model partD_model/src/d1_build_panel.py
uv run --project partD_model pytest partD_model/tests
```

Build log with row counts after every merge: `partD_model/_out/d1_build_log.txt`. Summary by brand and market:
`partD_model/_out/d1_panel_summary.md`.

## How it's built

1. **Duplicate clubs removed (new; see below).**
2. Coley's visits, `full_month == True`.
3. Mo's prices merged at the **club-month** level on `brand, county_fips, month` (all 28,589 club-months match).
4. Members = visits / Mo's yearly visits-per-member factor for the nest (`row == "year"`).
5. Summed to `county_fips_pr x brand x month`; price = visit-weighted mean `base_price`.
6. Izzy's market file merged on `county_fips_pr, month` (all match) and her brand counts on
   `county_fips_pr, month, brand` (all match).
7. Shares, within-nest shares, the logit dependent variable and instruments.

## Columns

| Column | Meaning |
|---|---|
| `county_fips_pr`, `county_name`, `state`, `month`, `brand`, `nest` | Keys. `month` is a `datetime.date` |
| `visits`, `members` | Advan visits and implied members (sum over the brand's clubs in the market) |
| `share` | members / adult population |
| `s0`, `inside_share` | Outside (no chain gym) share = 1 - sum of the 13 chains' shares |
| `nest_share`, `within_nest_share`, `ln_s_jg` | Nest's share of adults; brand's share of its nest; its log |
| `y` | ln(share) - ln(s0): the logit / nested logit dependent variable |
| `s0_le0`, `s0_2x`, `y_2x` | Market size check: `s0_le0` flags s0 <= 0 (none after de-duplication); `y_2x` uses market size = 2 x adults |
| `price` | Visit-weighted mean base price (Mo's definition: new-member list price, before promotions) |
| `upper_price`, `promo_price`, `promo_days` | Top tier (PF Black Card) and PF's 2026 $10 promo, for reference |
| `pf_post` | Share of the brand's visits from PF clubs already at the new price (DMA from Jan 2024, rest from Jul 2024; 0 for other brands) |
| `low_conf_price`, `low_conf_share` | Any / share of visits with a low-confidence price (for the robustness run) |
| `n_clubs`, `ln_n_clubs` | The brand's de-duplicated clubs in the market with a full month of visits |
| `n_rival_same_nest` | Other brands' clubs in the same nest and market (the plan's instrument for `ln_s_jg`) |
| `n_rival_other_nest`, `n_rival_brands_same_nest`, `n_brands_in_nest` | Other-nest clubs; rival brands in the nest; brands in the nest |
| `n_clubs_open_c` | Izzy's open-club count for the brand (includes duplicate POIs; reference only) |
| `adult_pop`, `median_income`, `median_income_moe`, `acs_year` | Izzy's ACS columns |
| `nyc_dma_share`, `share_nyc_dma` | Share of the brand's visits from NYC DMA clubs; Izzy's share of the county's gyms in the DMA |
| `n_pf_clubs`, `n_budget_clubs`, `n_premium_clubs`, `n_chain_clubs`, `n_other_gyms`, `n_all_gyms` | Izzy's counts (chain counts include duplicate POIs) |

## Two findings for the team

### 1. Advan lists some clubs twice (Coley, please look)

Advan often has two POIs for one club, both active for the whole period: an older one named after the company
("Planet Fitness, Inc.", "Town Sports International Holdings, Inc.") and a newer one named after the club
("Planet Fitness - Peekskill, NY"). Their visit counts differ, so summing them double-counts. The build treats
same-brand POIs **within 80 m or at the same street address** as one club and keeps one: the POI with the most
full months, then the one whose median visits are closest to its brand's median club.

- 58 locations, 120 POIs; **62 POIs dropped**: NYSC 33, Planet Fitness 6, Equinox 6, Crunch 5, Gold's Gym 5,
  Snap 3, Retro 2, Life Time 1, Blink 1. 762 -> 701 clubs with full months. Full list with names, addresses,
  visits and which one was kept: `partD_model/_out/d1_duplicate_clubs.csv`.
- One of them is a SoulCycle studio inside Equinox Mamaroneck.
- **Coley:** 6 of the 210 PF clubs and many NYSC control clubs are doubled in the event study too. Worth a
  rerun with the list above as a robustness check.
- **Mo:** the PF and Life Time factors are medians over clubs, so 6 + 1 duplicates barely move them; no change
  needed.
- Turn it off with `DEDUPE_METERS = 0` at the top of `d1_build_panel.py`.

### 2. Inside shares are high in the NYC suburbs

The 13 chains' implied members average 22% of adults, plausible for gym membership, but reach 61-67% in
Nassau, Suffolk and Staten Island and 54% in Manhattan and Orange County (max 87% in one month). Big suburban
clubs get 2-4x the Advan visits of the median club the factors are calibrated on, and some sit in malls (Gold's
Gym Middletown at the Galleria: ~30,000 visits a month). So s0 is small there.

What the model does about it: report the main spec with market size = adults (`y`), the same with 2 x adults
(`y_2x`), and one with market x month fixed effects, which absorb ln(s0) entirely, so that column doesn't depend
on market size at all.
