# Part C: market file summary

Built Dec 09, 2026 by `partC_markets/src/c2_build_markets.py`.

- **Markets:** 71 counties (9 CT planning regions + 62 NY counties) x
  44 full months (Feb 2023 - Sep 2026) = 3,124 rows in `market_county_month.parquet`.
- **Brand file:** 7,814 rows (county x month x chain with at least one open club).
- **ACS vintages used:** 2023, 2024 (5-year).
- **Nests:** budget: Blink, Crunch, Edge Fitness, Planet Fitness, Retro Fitness; premium: Anytime, Equinox, Gold's Gym, LA Fitness, Life Time, NYSC, Orangetheory, Snap Fitness.
- **Team choices in effect:** NEST_OVERRIDES={}, NON_MODEL_BRANDS=[],
  GYM_NAICS=('713940', '611620'), FIXED_ACS_YEAR=None.
- **Check vs. Coley's visits file:** 100.0% of chain club-months with visits are counted as open here.
- **CT planning regions that straddle the NYC DMA** (share of gyms inside): Naugatuck Valley Planning Region (09140) 19%; Western Connecticut Planning Region (09190) 97%.

| Month | PF clubs | Budget chain clubs | Premium chain clubs | Other gyms | All gyms |
|---|---|---|---|---|---|
| Feb 2023 | 187 | 350 | 352 | 9,953 | 10,655 |
| Sep 2026 | 207 | 357 | 338 | 10,003 | 10,698 |
