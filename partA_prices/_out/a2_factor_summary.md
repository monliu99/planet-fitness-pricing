# Visits-to-members factors

`members = Advan visits / visits_per_member[nest, year]`. Calibrated on Planet Fitness (budget) and Life Time (premium): median Advan visits per club-month in CT + NY (full months, Jun-Aug dropped) divided by members per club from filings.

| Nest | Year | Advan median visits | Members per club | Visits per member | Club-months |
|---|---|---|---|---|---|
| budget | 2023 | 10,321 | 7,158 | 1.442 | 1503 |
| budget | 2024 | 10,621 | 7,250 | 1.465 | 1722 |
| budget | 2025 | 11,103 | 7,210 | 1.540 | 1795 |
| budget | 2026 | 12,090 | 7,220 | 1.674 | 1236 |
| premium | 2023 | 4,502 | 4,484 | 1.004 | 108 |
| premium | 2024 | 4,998 | 4,500 | 1.111 | 140 |
| premium | 2025 | 5,668 | 4,444 | 1.275 | 144 |
| premium | 2026 | 6,016 | 4,366 | 1.378 | 96 |

**Recommended: the yearly factor** for each observation's nest and year. Advan's visits per club rise every year while filed members per club are flat, so one pooled factor would show Advan panel growth as member growth. 2026 uses Jan-May and Sep only.

Pooled alternative: budget 1.530 (alternative: mean of 4 yearly factors (coefficient of variation 0.07)); premium 1.192 (alternative: mean of 4 yearly factors (coefficient of variation 0.14))

Sensitivity rows (x0.5, x2 of the pooled factor) are in the CSV. A single factor per nest cancels out of within-nest shares and is absorbed by brand fixed effects; it moves only the outside-option share and elasticity levels.

For comparison, Life Time reports 11.25 true visits per membership per month (2023). Advan records far fewer visits per member, so that number must not be used with Advan visits.
