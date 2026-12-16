# Role A plan: prices & context (Mo)

Branch `mo-prices`. Folder `partA_prices/` (`src/`, `aux/`, `_out/`, `tests/`), handoff files in `data/clean/`.
Inputs: `project_plan.md` (sections 2 and 5), `TIMELINE.md`, Coley's `data/clean/visits_club_month.parquet`
(branch `coley-visits`, PR #2: 13 brands, months 2023-01 to 2026-10, `month` is `datetime.date`).

## Deliverables (one GitHub issue each, all under one milestone "Role A: prices & context")

### 1. Price file -> Holly, Wed Dec 9, 9pm
- `partA_prices/aux/price_events.csv` (hand-built, human-checkable): one row per brand x price spell:
  `brand, tier, base_price, valid_from, valid_to, source_url, source_date, accessed, note, confidence`.
- `partA_prices/src/a1_build_prices.py` expands spells to `data/clean/prices_chain_month.parquet`:
  `brand, month, base_price, nest, source` (+ `annual_fee`, `promo_price`, `price_note`).
  One row per brand x county x month, Jan 2023 - Oct 2026 (46 months), for every brand-county pair in Coley's file.
  (Changed from brand x month during the build: prices differ by state, and PF ran a $14.99 New York DMA test
  from Dec 15, 2023, so a single chain price would be wrong for 115 of 210 PF clubs.)
- **Brands:** all 13, labels copied exactly from Coley's file: Anytime, Blink, Crunch, Edge Fitness, Equinox,
  Gold's Gym, LA Fitness, Life Time, NYSC, Orangetheory, Planet Fitness, Retro Fitness, Snap Fitness.
- **Price definition:** lowest standard advertised monthly dues for a new member on a month-to-month or standard
  plan, before promotions, excluding enrollment and annual fees (annual fee kept in its own column). Where prices
  vary by club, use a CT/NY club's price; note the club and date.
- **History:** each chain's base price, held constant except for documented, dated changes (filings, earnings
  calls, trade press). No Wayback scraping (cut in the plan); Wayback used only to spot-check a few rows.
- **PF timing:** Classic $10 through June 2024, $15 from July 2024 (new members from June 28, 2024; matches
  Coley's event month 0 = July 2024). Black Card in its own spell row for reference.
- **2026 PF $10 promo** (through Sept 10, 2026): `promo_price` column only, `base_price` stays $15. Holly decides.
- **Competitor price changes:** actively search for documented 2023-2026 changes at the major chains (Crunch, Blink,
  LA Fitness, Equinox, Life Time) rather than defaulting to flat; flat only where no change is documented.
- **Grandfathering note for Holly and slides:** `base_price` is the new-member list price; existing PF Classic members
  stayed at $10 and Black Card was not part of the change, so a model using `base_price` for all visits understates
  price sensitivity. Stated in `price_note` and on slide 3. Upper tiers kept in `upper_price`.
- **Nest:** fixed per brand from its Jan 2024 base price (budget if <= $25), so no brand switches nest mid-panel.
  Flag brands within $5 of the cutoff.
- **2023 PF test markets:** find whether CT/NY clubs charged $14.99 (NY market test, fall 2023) or $12.99/$15 before
  July 2024. If yes, add a `state` column for PF rows (CT vs NY price) and tell Coley (affects treatment timing).
- **PF Black Card share:** quarterly share from earnings calls in `data/clean/pf_black_card_share.csv` (with
  `upper_price` in the price file) so Holly can weight Classic and Black Card prices; not baked into a column,
  since grandfathered Classic members make any single average an assumption.
- **Club-choice rule (franchise and NYC-priced chains):** one CT/NY club price per chain, chosen as the most common
  advertised price across CT/NY clubs found; NYC vs. elsewhere noted. Orangetheory = cheapest plan (4 classes/month).
- **History check:** at least one Wayback snapshot per brand near Jan 2024 so current prices aren't pushed back to 2023.
- **Not doing:** club-level Black Card scrape. planetfitness.com blocks scripted requests (Coley hit this);
  not circumventing it.

### 2. 10-K counts + visits-to-members factors -> Holly, Wed Dec 9, 9pm
- `data/clean/pf_10k_counts.csv`: PF members and clubs (system-wide, franchise, corporate) at fiscal year-ends
  2022-2025 plus latest quarter, each with filing URL and page.
- `partA_prices/src/a2_visit_factors.py` -> `data/clean/visits_to_members.csv` (`nest, visits_per_member, method, inputs, source`):
  - Budget: Advan PF visits per club-month (CT + NY, full months, median) / PF members per club (10-K).
  - Premium: same method with Life Time (memberships / centers from its filings) instead of the plan's raw
    13 visits/member, so both nests are on Advan's scale. Report the 13-visit number as a comparison.
  - Uses median, not mean (Life Time's Advan visits are skewed: median 5,461 vs mean 22,324 across 17 clubs).
  - Ship with x0.5 / x2 sensitivity rather than refining further (a single factor per nest cancels from within-nest
    shares and is absorbed by brand FE; it moves only the outside share and elasticity levels). Check year-by-year stability.
  - Full months only; Advan months matched to the 10-K fiscal year; PF calibration excludes Jun-Aug (free High School
    Summer Pass visits). The 13-visit benchmark is exported alongside so Holly can run a sensitivity check.

### 3. Instrument check with Holly, Fri Dec 11, 9pm
- `partA_prices/src/a3_first_stage.py`: first stages for price and within-nest share on Holly's
  `estimation_panel.parquet` (plan's instruments: rival clubs in the same nest in the county; PF post-June-2024).
  Reports first-stage F and coefficients to `_out/a3_first_stage.md`.
- Deferred until after Thursday's freeze; run on Holly's code and real panel, not a simulated one. Reports (i) price
  variation left after brand FE, (ii) alpha with and without brand FE and with PF x calendar-month FE, (iii) the
  rival-count first stage under Holly's exact FE. With brand FE, price = 10 + 5 x PF x post, so the PF-post
  instrument is trivially strong and IV = OLS: warn Holly now.

### 4. Slides 2-3 draft -> Elena, Sat Dec 12, 9pm
- `partA_prices/_out/A_slides_2_3_draft.md`: slide 2 (PF background, June 2024 increase as a natural experiment,
  grandfathering of existing members), slide 3 (data and key assumptions: Advan, prices, visits-to-members, region).
- One chart: price timeline by chain, budget vs. premium (house chart style).

## Tests (`partA_prices/tests/`, pytest)
- Price file: exact column set; one row per brand x county x month; 46 months; brand-county pairs equal Coley's; no missing price;
  nest matches the $25 rule; every row has a source; PF = 10 in June 2024 and 15 in July 2024.
- Factors: year-by-year stability of the PF factor; sensitivity rows present.
- Nest constant within brand; spells neither overlap nor leave gaps; `month` is `datetime.date` like Coley's file.
- First stage: recovers a known first-stage coefficient on simulated data.

## Research method
- Up to 3 parallel research agents: (a) budget chains, (b) premium chains, (c) PF 10-K + Life Time filings.
  Each returns rows with source URLs; I spot-check at least one source per brand before it goes in.
- Mo checks every source in `price_events.csv` before the PR goes to Holly (course rule: each member verifies the work).

## Risks
- Franchise chains (Anytime, Snap, Crunch, Gold's) price by club; a single CT/NY price is an approximation.
- Little documented history for private chains: most will be flat across the window.
- Brands near the $25 cutoff (e.g. Crunch, Edge) could flip nest; flagged, rule unchanged unless the team decides.

## Workflow
- Plan reviewed by a Claude reviewer and Antigravity before Mo approves.
- After approval: milestone + 4 issues in the team repo; commits reference them (`Closes #N`).
- Diff reviewed by both reviewers before the PR goes to Holly (deliverables 1-3) and Elena (4).

## Review log
- Antigravity (Dec 8): folded in competitor-change search, grandfathering note, calibration filters, a3 deferral.
  Declined: dropping the dual review and GitHub issues (Mo asked for both).
- Claude reviewer (Dec 8): folded in all eight findings (2023 NY test, fixed nest, Black Card-weighted price,
  Wayback check, factor sensitivity, club-choice rule, extra tests, a3 redesign on Holly's real spec).
- Antigravity diff review (Dec 8): approved; fixed all four findings: club-level merge instructions for CT planning
  regions, yearly visits-to-members factors as the recommendation (Advan panel drift) + Life Time 2022 club count,
  nest-borderline and NYSC notes, promo region precedence + Black Card share built by a0.
- Antigravity slides review (Dec 8): fixed all five findings: "advertised monthly price" (some plans need a
  12-month contract), chain-average ranges, mid-Dec 2023 test date, 762 full-month clubs plus Life Time's Advan
  rate, July 2024 label on the chart, nest rule moved to Holly's slide 7.
