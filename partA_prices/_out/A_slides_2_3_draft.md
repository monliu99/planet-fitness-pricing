# Role A: draft slides 2–3 (background, natural experiment, data and assumptions)

Numbers come from `data/clean/` and `partA_prices/_out/` as of Sat Dec 12, including Holly's estimation panel
(slide 3). The slides themselves are in `A_slides_2_3.pptx`.

---

## Slide 2: Planet Fitness and its first price increase since 1998

**Title (takeaway):** Planet Fitness raised its $10 price by 50%, at two different times in two places

**Figure:** `partA_prices/_out/a4_price_timeline.png` (advertised monthly price by chain, budget vs. premium, CT + NY)

**Bullets**
- ~21.5M members and 2,962 clubs (Sep 2026); the Classic card was $10 a month from 1998 to 2024
- Two price changes for new Classic members:
  - New York area (NYC, Long Island, Westchester, Hudson Valley, Fairfield County CT): **$14.99 from mid-Dec 2023**,
    a company market test (over half of our PF clubs)
  - Rest of CT + NY: **$15 from Jun 28, 2024**, the national change
- Two dates give two before-and-after comparisons against nearby rival gyms, one per region
- Even at $15, PF is still at the bottom of the market (2026 chain averages: budget rivals $16–$25, premium $39–$350)
- Two things soften the increase: existing members kept $10 (grandfathered), and ~62–68% of members are on the
  Black Card ($24.99), which didn't change outside the NY area

**Speaker notes:** Planet Fitness kept its Classic price at $10 for 26 years, so the 2024 increase is a rare,
large and well-documented price change. It also happened at two different times, since the company tested
$14.99 in the New York area six months before the national change, which lets us compare clubs that faced the
new price with clubs that didn't yet. The increase only applied to new members, though, and most members are on
the Black Card, so we expect a smaller and more gradual effect on visits than a 50% headline would suggest. The NY
area also tested a $29.99 Black Card from Jun 28, 2024, which is why Coley's cleanest NY comparison is Jan–Jun
2024.

---

## Slide 3: Data and key assumptions

**Title (takeaway):** We measure demand with visits to 701 gyms in CT and NY, priced month by month

**Bullets**
- **Visits:** Advan foot traffic (phone location data, via Yale's Dewey access), 701 clubs of 13 chains after
  removing duplicate listings, full months Feb 2023 – Sep 2026; 204 are Planet Fitness
- **Prices:** the lowest advertised monthly price for a new member (some require a 12-month contract), by chain,
  county and month, from archived chain websites and earnings calls; every observed change has a dated source. A
  change counts from its first full month
- **Visits to members:** Advan sees only ~1.4–1.7 visits per PF member a month (~1.0–1.4 for Life Time, which
  reports 11 real visits per membership), so we convert visits to members with yearly factors calibrated on PF
  and Life Time filings
- **Markets:** 51 markets by month (42 NY counties, 9 CT planning regions); market size is the adult population,
  checked at twice that

**Speaker notes:** Advan counts phone visits, not members, so the main assumption is how we turn one into the
other. We take the number of members per club from Planet Fitness's and Life Time's filings and divide it into the
typical number of Advan visits per club, separately for each year, because Advan's sample grows over time while
members per club stay flat. Members per club are national averages, so we assume CT and NY clubs are typical. Prices are by county because PF's New York-area test means one chain-wide price would
be wrong for over half of PF's clubs in early 2024. Franchise chains (Anytime, Snap, Crunch, Gold's) set prices
club by club, so their prices are a typical club's, not every club's. Where a chain's price history has
gaps, we carry the nearest observed price forward or back.

**Limits (one line on the slide, or move to slide 9):** visits are not revenue; prices exclude promotions and
annual fees; franchise prices are approximate.

---

## Notes for teammates
- **Coley (B):** slide 4 currently explains the two price dates and grandfathering. If slide 2 keeps them, slide 4
  can cut them to one line and go straight to the results.
- **Holly (D):** the nest rule (budget = $25 a month or less in Jan 2024), the outside option and the
  instruments stay on your slide 7; slide 3 only states the data assumptions (701 clubs and 51 markets, from your
  panel). The instrument check is in `partA_prices/_out/a3_first_stage.md`.
- **Elena (E):** the chart is a 300-dpi PNG in the class chart style; the bullets are written to be cut.

## Sources
- Members and clubs (Sep 2026): PF Q3 2026 release,
  https://www.sec.gov/Archives/edgar/data/1637207/000163720726000047/plntq32026pressreleaseex991.htm
- $10 since 1998: https://www.cbsnews.com/news/planet-fitness-raises-membership-fee-for-first-time-since-1998
- NY-area $14.99 test: PF Q4 2023 earnings call,
  https://www.fool.com/earnings/call-transcripts/2024/02/22/planet-fitness-plnt-q4-2023-earnings-call-transcri/
- $15 from Jun 28, 2024 and the $29.99 Black Card test: PF Q2 2024 earnings call,
  https://www.fool.com/earnings/call-transcripts/2024/08/06/planet-fitness-plnt-q2-2024-earnings-call-transcri/
- Existing members keep $10: https://fortune.com/2024/05/10/planet-fitness-price-hike-classic-membership/
- Black Card share (62–68%, 2022–2026): `data/clean/pf_black_card_share.csv` (earnings calls)
- Life Time visits (135 a year per membership, 2023):
  https://www.sec.gov/Archives/edgar/data/1869198/000186919824000005/lth-20231231xex991.htm
- All other prices: `partA_prices/aux/price_events.csv` (one source URL and quote per price spell)
