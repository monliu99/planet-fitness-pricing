# Role B: draft slides 4–5 (Advan foot traffic, CT + NY)

Numbers from `_out/b_did_table.csv` (run Tue Dec 8, afternoon: staggered timing, NYC DMA test from Dec 2023).
If b3/b4 are rerun, update the numbers here.

**What changed (Dec 8 pm):** Mo found that PF charged $14.99 in the NYC DMA from mid-Dec 2023, a company market
test (Q4 2023 earnings call), six months before the national $15. 115 of our 210 PF clubs are in the DMA, so the
analysis now uses two price dates. The old "+5.4%" and "+0.4% net of pre-trend" numbers are retired.

---

## Slide 4: PF vs. competitor visit trends

**Title (takeaway):** No break in Planet Fitness's growth vs. competitors at either price change

**Figure:** `_out/b_yoy_gap.png` (PF's year-over-year visit growth minus competitors' in the same region, NYC DMA
and rest of CT + NY side by side). Backup: `_out/b_trends.png` (raw monthly index; shows the seasonality).

**Bullets**
- Advan foot traffic, Feb 2023 – Sep 2026: 210 PF clubs vs. ~550 competitor clubs (12 chains) in CT + NY
- The price rose at two different times: **NYC DMA $14.99 from mid-Dec 2023** (PF's market test, 115 clubs),
  the **rest of CT + NY $15 from Jun 28, 2024** (national change, 95 clubs)
- NYC DMA: PF's growth vs. competitors in its first year at $14.99 was about the same as the year before
  (+0.3 pp)
- Rest of CT + NY: PF was already out-growing competitors by ~5 pp a year before the change, and kept doing so
  after it (+5.1 pp)

**Speaker notes:** Only *new* members paid more; existing members kept $10. PF's visits swing ~30% within a year
(New Year joiners, the free High School Summer Pass), so each month is compared with the same month a year
earlier. If price-sensitive joiners had stayed away, the bars would drop after the dashed line. They don't.

---

## Slide 5: Event study, two price changes

**Title (takeaway):** A ~50% price increase for new members left PF foot traffic unchanged

**Figure:** `_out/b_event_study.png` (one panel per region, each around its own price date)

**Bullets**
- **NYC DMA ($14.99 test, the cleanest comparison: 115 PF clubs among ~420 local competitors):** PF vs.
  competitors **−0.2%** (95% CI −3.7 to +3.4); Jan–Jun 2024, when only the Classic price had changed, −1.6%
  (−4.7 to +1.6). Across all specifications −0.7% to +1.0%; even with wider county-clustered CIs we can
  **rule out a traffic drop bigger than ~5%**
- **Rest of CT + NY ($15, Jun 2024):** +9.8% (+5.9 to +13.8), but PF there was already ~9% ahead in the
  placebo months before the change. A trend, not a price effect: no break at the change
- All PF clubs together: +3.8% (+1.1 to +6.6); we don't read this as the price *raising* traffic
- Why: grandfathering meant only new joiners paid more, and $15 is still at the bottom of the market. For PF:
  +50% revenue per new member with no visible loss of traffic

**Speaker notes:** Club, month and chain × calendar-month fixed effects (each chain its own seasonal pattern);
one post dummy per region, so clubs already at the new price are never used as controls (validated on simulated
data with two price dates: bias ≈ 0, CI coverage 91–94%; matches pyfixest exactly). SEs clustered by club;
county clustering widens the NYC CI to −5.0 to +4.8. Limits: visits are not members or revenue; PF-wide shocks
(national ads, Blink's closures) can't be fully separated from the price; and from Jun 28, 2024 PF also tested
a $29.99 Black Card in the NYC DMA, which is why the Jan–Jun 2024 window is the cleanest NYC estimate.

**Backup slide:** `_out/b_event_study_robust.png` (5 specifications × 2 regions) + the table in `_out/b_go_no_go.md`.

---

## Hand-offs to teammates
- **Izzy (C):** `data/clean/fitness_pois_ct_ny.parquet` (all CT/NY gym POIs incl. independents). Merge ACS 2022+
  on `county_fips_pr` (CT planning regions). New column `nyc_dma` on every file.
- **Holly (D):** `data/clean/visits_club_month.parquet` (`club_id, brand, county_fips, county_fips_pr, nyc_dma,
  month, visits, full_month`). Use `full_month == True`. Merge Mo's prices on `brand, county_fips, month` at the
  club-month level. PF's NYC DMA test gives real price variation Dec 2023 – Jun 2024 (DMA $14.99 vs $10
  elsewhere); the event study points to low price sensitivity, so expect a small PF price coefficient.
- **Mo (A):** timeline now matches your price file (`price_region = ny_dma`, same 15 counties); your file
  already covers all 13 chains, including the 5 extra ones.
- **Elena (E):** slide 4's figure can replace a separate descriptive trend plot, or use `b_trends.png`.
