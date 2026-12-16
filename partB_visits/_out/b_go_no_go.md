# Advan go/no-go (Role B): **GO** — Tue Dec 8, 00:54 (results revised Dec 8 pm: NYC DMA price timing)

The real Advan panel exists and is ready for C and D. The Dewey pull (Weekly Patterns Plus, national, filtered on
the HPC to CT + NY gyms) finished overnight in ~1 h (Slurm job 4512515, one data vintage pulled Dec 7-8).

## What we have (`data/clean/`)
| File | What | For |
|---|---|---|
| `visits_club_month.parquet` | 766 clubs × month, visits, `full_month` flag, `county_fips` + `county_fips_pr`, `nyc_dma` | D (panel), B (event study) |
| `visits_club_week.parquet` | same clubs × week | B (weekly robustness) |
| `fitness_pois_ct_ny.parquet` | every CT/NY gym POI incl. independents (10,920: 2,499 CT, 8,413 NY) with county codes | C (competitor counts) |

- **Months:** full months **Feb 2023 → Sep 2026** (44). Drop Jan 2023 and Oct 2026 (partial weeks). 95% of rows are full months.
- **Clubs by brand × state** (clubs ever observed):

| Brand | CT | NY | | Brand | CT | NY |
|---|---|---|---|---|---|---|
| **Planet Fitness** | **45** | **165** | | Life Time | 2 | 15 |
| Blink | – | 62 | | Orangetheory | 18 | 85 |
| Crunch | 6 | 58 | | Retro Fitness* | – | 31 |
| Anytime | 24 | 20 | | NYSC / Town Sports* | 1 | 70 |
| LA Fitness (incl. Esporta) | 8 | 43 | | Edge Fitness* | 15 | – |
| Equinox | 3 | 50 | | Snap Fitness* | 7 | 16 |
| | | | | Gold's Gym* | 1 | 17 |

  \* not in the plan's chain list; found in the data and kept (budget/mid gyms). **A: we need base prices for these
  five** if D uses them; the event study also reports a "plan chains only" version.
- Panel is stable: ~700 clubs every month; PF grows 185 → 207 (25 openings, 3 closures); Blink loses 12 clubs
  after its Aug 2024 bankruptcy.
- Visits are Advan's scaled estimates (median PF club ≈ 11,000 visits/month).

## Event study results (real data, revised Tue Dec 8 pm)
**Timing fix (thanks to Mo):** PF charged **$14.99 in the NYC DMA from mid-Dec 2023**, a company market test
kept at $14.99 even during national sales (Q4 2023 earnings call), six months before the national $15 on
Jun 28, 2024. 115 of our 210 PF clubs are in the DMA (NYC, Long Island, Westchester, Hudson Valley, Fairfield
County CT; same 15 counties as Mo's `regions.csv`). The event study now uses each club's own price date. The
morning's "+5.4%" and "+0.4% net of pre-trend" numbers are **retired**: the pre-trend placebo (Feb–Apr 2024) was
already after the price change for the DMA clubs.

**Headline (unchanged, now better supported): no sign that the price increase hurt Planet Fitness foot traffic.**
In the NYC DMA, where PF clubs compete with ~420 local competitor clubs, PF's visits relative to competitors did
not move after $14.99. Outside the DMA, PF kept the lead over competitors it already had before Jun 2024.

| Spec (club, month and chain × calendar-month FE; SEs clustered by club) | NYC DMA ($14.99 from Dec 2023) | Rest of CT + NY ($15 from Jun 2024) | All PF |
|---|---|---|---|
| **DiD (baseline)** | **−0.2%** (−3.7 to +3.4) | +9.8% (+5.9 to +13.8) | +3.8% (+1.1 to +6.6) |
| SEs clustered by county (~50 counties) | −0.2% (−5.0 to +4.8) | +9.8% (+5.2 to +14.5) | +3.8% (+0.2 to +7.5) |
| DMA test window Jan–Jun 2024 (only the Classic price had changed) | −1.6% (−4.7 to +1.6) | | |
| Year 1 / year 2+ | −1.2% / +0.4% | +7.3% / +12.0% | +2.7% / +4.6% |
| Balanced · no Blink · plan chains · weekly | −0.1 · −0.4 · −0.7 · +0.2% | +9.9 · +9.6 · +9.3 · +10.2% | 3.3 to 4.2% |
| County × month FE (PF vs competitors in the same county) | +0.8% (−2.5 to +4.3) | +5.7% (+0.1 to +11.7) | +2.7% |
| Region-specific month FE + seasonality | +1.0% (−2.6 to +4.7) | +9.0% (+3.5 to +14.7) | +4.2% |
| Imputation estimator (FEs fit on untreated months only) | −0.5% | +10.4% | +3.9% |
| **Placebo months before the change** (event study) | see note 2 | **+8 to +11%** (Feb–Apr 2024) | |
| Extrapolating each region's PF pre-trend (fragile) | −12.7% (−26.7 to +4.1): not informative | −3.7% (−8.8 to +1.6) | |
| Naive: month FE only (ignores PF's own seasonality) | +0.7% | +8.7% | +3.9% |

How to read it:
1. **NYC DMA is the cleanest test.** A ~50% higher price for new members, and PF's visits vs. local competitors
   stayed flat: about 0% in every specification (−0.7% to +1.0%), and its year-over-year gap vs. competitors in
   the first year at $14.99 was +0.3 pp (`_out/b_yoy_gap.png`). Even with county-clustered CIs **we can rule out
   a drop bigger than ~5%.** The Jan–Jun 2024 window matters because from Jun 28, 2024 PF also tested a $29.99
   Black Card in the DMA (Mo's price file).
2. DMA event-study points just before the test (Sep–Nov 2023, −3% to −8%) are not a pre-trend: the same dip
   recurs every fall (Nov 2024 −9%, Nov 2025 −5%), i.e. DMA PF clubs have a deeper fall trough than PF clubs
   elsewhere. The region-specific seasonality spec absorbs it and gives +1.0%. Our data start Feb 2023, so there
   is no year-earlier comparison for the DMA's pre-test months, and a DMA trend can't be estimated from 10
   months (the trend spec's CI spans −27% to +4%, and on simulated data with no true trend its SD is 5 pp).
3. **Rest of CT + NY:** PF was already ~9% ahead of competitors in Feb–Apr 2024 vs. a year earlier (YoY gap
   +5 pp before, +5 pp after); the +9.8% is that trend continuing, not a price effect. Net of the trend
   −3.7% (−8.8 to +1.6), but that rests on extrapolating a trend, so treat it as a sensitivity check.
4. All PF together (+3.8%) mixes ~0 in the DMA with the trend outside it. **We should not claim the price
   increase raised visits.**
5. Why so small: existing members kept $10 (grandfathering), so the price only reached new joiners, and $15 is
   still at the bottom of the market. Visits ≠ revenue: PF got +$5/month from every new member with no visible
   loss of traffic.
6. Design: PF's visits swing ~30% within a year (Jan and Jun–Aug peaks: New Year joins, the free High School
   Summer Pass; Sep–Dec trough); competitors' don't, so every spec has chain × calendar-month FE. One post dummy
   per region, so clubs already at the new price never serve as controls. Validated on simulated data with two
   price dates and the real county structure (100 draws: bias ≈ 0, CI coverage 91–94% for club- and
   county-clustered SEs); matches pyfixest exactly.
7. Limits: visits are not members or revenue; PF-wide shocks (national ads, the summer pass, Blink's closures
   sending members to PF) can't be fully separated from the price, though the DMA's earlier date now gives a
   second, separately timed change.
8. For Holly (D): PF's DMA test gives genuine cross-sectional price variation (Dec 2023 – Jun 2024: $14.99 in the
   DMA vs $10 elsewhere), which helps the price coefficient. Expect it to be small for PF.

Figures for slides 4–5: `_out/b_yoy_gap.png` (slide 4), `_out/b_event_study.png` (slide 5),
`_out/b_trends.png` (raw, shows the seasonality), `_out/b_event_study_robust.png` (backup). Tables:
`_out/b_did_table.csv`, `_out/b_event_study_coefs.csv`.

## Caveats / agreements needed
1. **CT counties — resolved:** Advan uses the 8 old CT counties. Every file now also has `county_fips_pr`
   (the 9 planning regions used by 2022+ ACS). **C: merge ACS on `county_fips_pr`.**
2. **Advan re-ids fixed:** 10 Esporta clubs rebranded to LA Fitness in Aug 2024 and got new ids; they are
   merged back into one club each (plus 2 duplicate POIs dropped). Without this, LA Fitness would show fake
   closures right after PF's increase.
3. **Blink closures** right after PF's national increase: shown with Blink dropped from the control group and
   on a balanced panel.
   **NYC DMA flag:** every file has `nyc_dma` (Fairfield CT + 14 NY counties, from Advan's `county_fips`).
4. **Advan's device panel shifts over time:** we interpret PF *relative to* competitors (month FE), not levels.
5. **Masked names:** ~4,700 CT/NY gym POIs are unnamed ("fitness and recreational sports centers"). Fine for
   C's counts; they can't be assigned to chains. (8 POIs have a missing or out-of-state county: drop them.)
6. **Coverage check (optional, manual):** PF's site blocks scripts; a 5-min count at planetfitness.com/clubs for
   CT + NY would confirm how many of PF's clubs Advan catches (it has 45 + 165).

## Sources for the price timeline (for A)
- NYC DMA market test at $14.99 from mid-Dec 2023, kept during national sales (Q4 2023 call, Feb 22, 2024):
  https://www.fool.com/earnings/call-transcripts/2024/02/22/planet-fitness-plnt-q4-2023-earnings-call-transcri/
  (Wayback club pages in Mo's `partA_prices/aux/price_events.csv`: Manhattan, New Rochelle, Trumbull CT)
- Announcement, $10 → $15 for new Classic members, existing members keep $10 (CFO, Q1 2024 call):
  https://fortune.com/2024/05/10/planet-fitness-price-hike-classic-membership/ ,
  https://www.cbsnews.com/news/planet-fitness-raises-membership-fee-for-first-time-since-1998
- Effective Jun 28, 2024 for new members; members who joined before are locked in at $10 (Q2 2024 call, Aug 6, 2024):
  https://seekingalpha.com/article/4711065-planet-fitness-inc-plnt-q2-2024-earnings-call-transcript ,
  https://investor.planetfitness.com/investors/press-releases/press-release-details/2024/Planet-Fitness-Inc.-Announces-Second-Quarter-2024-Results/default.aspx
- Third-party PF club counts for CT/NY (coverage check): `aux/pf_clubs_ct_ny_reference.md`
