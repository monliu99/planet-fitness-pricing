# Role A handoff to Holly (D): prices, counts, visits-to-members

All files are in `data/clean/`. Rebuild with `python partA_prices/src/a0_curate_spells.py`,
`python partA_prices/src/a1_build_prices.py` and
`python partA_prices/src/a2_visit_factors.py` (needs Coley's `data/clean/visits_club_month.parquet`); tests in
`partA_prices/tests/` (`pytest partA_prices/tests`).

## 1. `prices_chain_month.parquet`: one row per brand x county x month

Every brand-county pair in Coley's visits file (listed in `partA_prices/aux/brand_counties.csv`) x 46 months
(Jan 2023 - Oct 2026). `county_fips` is Coley's `county_fips` (old CT counties, e.g. 09001 Fairfield).

**Merge at the club-month level first**, then aggregate to your market geography. Coley's file also has
`county_fips_pr` (CT planning regions, used for 2022+ ACS). Two planning regions (Naugatuck Valley 09140,
Western CT 09190) mix Fairfield County towns (NY DMA) with towns outside it, so a price file keyed on planning
regions would be wrong for PF in Dec 2023 - Jun 2024:

```python
visits = pd.read_parquet("data/clean/visits_club_month.parquet")
prices = pd.read_parquet("data/clean/prices_chain_month.parquet")
club = visits.merge(prices, on=["brand", "county_fips", "month"], how="left", validate="m:1")
assert club.base_price.notna().all()   # checked: all 32,416 club-months match
# then aggregate to (market, brand, month): sum visits, visit-weighted mean of base_price
```

Why county, not chain: prices differ by place. Orangetheory Basic is $79 in Stamford and $119 in Manhattan, and
**Planet Fitness charged $14.99 in the New York DMA from Dec 15, 2023** (a company market test covering NYC, Long
Island, Westchester, the Hudson Valley and Fairfield County, CT), while the rest of CT and NY stayed at $10 until
the national $15 on June 28, 2024. That gives PF real cross-sectional price variation for Dec 2023 - Jun 2024
(115 of Coley's 210 PF clubs are in the DMA).

| Column | Meaning |
|---|---|
| `brand`, `state`, `county_fips` | Exactly Coley's labels and codes |
| `month` | `datetime.date`, first of month (same type as Coley's file) |
| `base_price` | Lowest standard monthly dues for a new member, before promotions, excluding enrollment and annual fees. A month takes the price in effect on its 1st, so a change shows from the first full month at the new price (same timing as Coley's event study) |
| `nest` | `budget` / `premium`, fixed per brand from its Jan 2024 base price, averaged over its states (budget if <= $25) |
| `source` | URL for the base price in that month |
| `price_region` | `statewide`, or `ny_dma` when the New York DMA price overrides it |
| `tier`, `annual_fee` | Name of the base plan; its annual fee where known |
| `upper_tier`, `upper_price` | Top standard tier (e.g. PF Black Card), where known |
| `promo_price`, `promo_days` | Limited-time new-member offer and the days it ran that month (PF's $10 Classic, Aug 31 - Sep 10, 2026); `base_price` is not changed by promos |
| `confidence`, `price_note` | Source quality (high/medium/low) and caveats |

Every number traces to a row in `partA_prices/aux/price_events.csv` (source URL, date, exact quote). How it is
built: raw research observations in `aux/research/` -> curation decisions in `aux/price_spells_spec.csv` (which
observation, which state, which dates, why) -> `price_events.csv` -> monthly file. A price runs from its first
sighting until the next price is seen; prices carried back before the first sighting are marked `low` confidence.
Unused observations stay in `price_events.csv` as `series = reference` (e.g. Life Time's average dues per member).

## 2. `visits_to_members.csv`: convert Advan visits into members

`members = visits / visits_per_member` for the brand's nest **and year**: use the `row == "year"` rows (merge on
`nest` and the observation's year). Budget is calibrated on Planet Fitness, premium on Life Time, both on Advan's
visit scale. Use the yearly factor, not one pooled number: Advan's visits per club rise every year (budget
1.44 -> 1.67, premium 1.01 -> 1.38) while filed members per club stay flat, so a pooled factor would show Advan
panel growth as member growth, more for premium. 2026 uses Jan-May and Sep only (Q4 not reported yet; Jun-Aug
dropped for PF's free teen summer pass). `row == "pooled"` and its `sensitivity_x0.5` / `sensitivity_x2` rows are
for robustness checks.

**Do not use the plan's 13 visits per member for premium gyms.** That is Life Time's own count of real visits;
Advan records about one visit per member per month, so mixing the two would shrink premium members about 10x.

## 3. `chain_counts.csv`

Planet Fitness and Life Time members (memberships) and clubs at each year-end 2022-2025 and Sep 30, 2026, each
with its SEC filing URL and quote. Use for national shares or sanity checks.

## 4. `pf_black_card_share.csv`

Built by `a0_curate_spells.py` from the research rows. Share of PF members on Black Card, quarterly where reported (62.5% at end-2022, 61.9% end-2023, 64% end-2024,
66.5% end-2025, about 68% in Q3 2026), each with source. Use it to weight Classic and Black Card prices if you want
an average price per PF member instead of the new-member Classic price.

## Caveats for the model and the slides

- **Price variation.** With brand fixed effects, the remaining price variation is within-brand changes over
  time and across places: PF's New York DMA test ($14.99 from Jan 2024 vs $10 elsewhere), PF's national $15
  (Jul 2024), and dated competitor changes (Life Time, Equinox, NYSC, Orangetheory CT, Edge, Gold's, Crunch NY).
  Much of it is still PF, so the price coefficient leans on the same events as Coley's DiD.
- **Treatment timing for Coley's event study:** NY DMA PF clubs (NYC, Long Island, Westchester, Hudson Valley,
  Fairfield County CT) went to $14.99 on Dec 15, 2023, not Jul 2024. Coley's b4 already splits them (DMA cohort
  from Jan 2024, the rest from Jul 2024), and the price file uses the same first-full-month timing.
- **Grandfathering and Black Card dilute the change.** Only new Classic members paid $15; existing members stayed
  at $10, and most PF members are on Black Card (62-68%, see file 4), which did not change in June 2024. Visits
  come from all members, so a model using `base_price` will understate price sensitivity.
- **Franchise chains price by club.** One representative club per brand and state; the spread is in
  `price_events.csv` (`series = reference`).
- **Low-confidence prices:** Anytime and Snap (seen only from fall 2025, carried back), LA Fitness (seen only
  2025-26), Blink before Aug 2024, Equinox 2023. Use `confidence` to run the model without them as a check.
- **Equinox base = All Access** (national, dated history), not the cheaper club-specific Select ($240-270).
- **NYSC base = Passport with a 1-year commitment** from Sep 2024 (the lowest advertised; month-to-month is $10 more).
- **Nest borderline:** Retro Fitness ($24.99) and Crunch NY ($21.99 -> $24.99) sit just under the $25 cutoff.
  The rule puts them in budget; a cutoff of $24 would move them to premium. Worth one robustness run.
