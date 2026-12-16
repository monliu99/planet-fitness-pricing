# Part D: estimation panel summary

Built by `partD_model/src/d1_build_panel.py`. One row per market (`county_fips_pr`) x brand x month.

- **Rows:** 7,792; **markets:** 51; **months:** 44 (2023-02-01 to 2026-09-01); **market-months:** 2,204; **brands:** 13
- **Market size:** adult population (ACS). Mean inside share 22.0%, median 18.5%, max 86.8%.
- **Brand alone in its nest** (within-nest share = 1): 20.6% of rows.
- **Rows with any low-confidence price:** 21.5%.

## By brand

| Nest | Brand | Rows | Markets | Mean price | Price SD | Mean share of adults |
|---|---|---|---|---|---|---|
| budget | Planet Fitness | 2,024 | 46 | $13.29 | 2.37 | 12.17% |
| budget | Blink | 331 | 8 | $22.30 | 0.71 | 3.95% |
| budget | Crunch | 891 | 23 | $21.01 | 5.89 | 2.64% |
| budget | Retro Fitness | 412 | 10 | $24.99 | 0.00 | 5.34% |
| budget | Edge Fitness | 220 | 5 | $14.15 | 2.45 | 10.81% |
| premium | LA Fitness | 586 | 14 | $38.37 | 2.34 | 10.01% |
| premium | Equinox | 318 | 8 | $323.51 | 14.77 | 4.76% |
| premium | Life Time | 220 | 5 | $281.82 | 44.64 | 5.38% |
| premium | Orangetheory | 1,012 | 23 | $109.22 | 18.98 | 1.51% |
| premium | NYSC | 396 | 9 | $90.44 | 7.46 | 1.99% |
| premium | Gold's Gym | 208 | 6 | $42.11 | 1.43 | 8.31% |
| premium | Anytime | 661 | 17 | $49.99 | 0.00 | 2.51% |
| premium | Snap Fitness | 513 | 13 | $54.44 | 15.01 | 2.63% |

## Markets with the highest inside share (mean over months)

| Market | Name | Inside share |
|---|---|---|
| 36085 | Richmond County | 67.1% |
| 36103 | Suffolk County | 65.2% |
| 36059 | Nassau County | 60.7% |
| 36061 | New York County | 54.5% |
| 36071 | Orange County | 54.1% |
| 09120 | Greater Bridgeport Planning Region | 37.0% |
| 36027 | Dutchess County | 35.8% |
| 36119 | Westchester County | 35.5% |

Inside shares above ~30% are more than plausible gym membership. Big suburban clubs get 2-4x the Advan visits of the median club the visits-to-members factors are calibrated on, and some sit in malls. 0 market-months have s0 <= 0 (`y` missing there); `y_2x` uses market size = 2 x adults and is defined everywhere. See `partD_model/HANDOFF_D.md`.
