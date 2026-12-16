# Part C: heterogeneity results (slide 6)

Change in PF visits vs. competitor gyms after the price increase, % (95% CI). Built by `partC_markets/src/c3_heterogeneity.py`; full table in `c3_heterogeneity_table.csv`.

## baseline

| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |
|---|---|---|---|---|---|
| income | NYC area | -1.5% (-6.0 to +3.3) | +1.5% (-3.6 to +6.8) | +3.0% (-3.8 to +10.2), p = 0.39 | 67 (9) / 48 (6) |
| income | Rest of CT + NY | +11.2% (+5.7 to +17.0) | +8.3% (+3.3 to +13.6) | -2.6% (-8.9 to +4.1), p = 0.44 | 49 (20) / 46 (12) |
| competition | NYC area | +3.1% (-1.4 to +7.8) | -4.5% (-9.4 to +0.8) | -7.3% (-13.4 to -0.9), p = 0.03 | 66 (11) / 49 (4) |
| competition | Rest of CT + NY | +8.2% (+1.8 to +14.9) | +11.6% (+8.3 to +14.9) | +3.1% (-3.3 to +10.0), p = 0.35 | 50 (25) / 45 (7) |
| all_gyms | NYC area | -2.4% (-7.8 to +3.3) | +1.9% (-2.1 to +6.1) | +4.4% (-2.4 to +11.7), p = 0.21 | 59 (10) / 56 (5) |
| all_gyms | Rest of CT + NY | +8.7% (+2.6 to +15.2) | +11.0% (+7.5 to +14.6) | +2.1% (-4.2 to +8.8), p = 0.52 | 50 (26) / 45 (6) |

## SEs clustered by market

| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |
|---|---|---|---|---|---|
| income | NYC area | -1.5% (-6.9 to +4.3) | +1.5% (-4.2 to +7.5) | +3.0% (-4.6 to +11.1), p = 0.44 | 67 (9) / 48 (6) |
| income | Rest of CT + NY | +11.2% (+5.0 to +17.8) | +8.3% (+2.3 to +14.6) | -2.6% (-10.0 to +5.4), p = 0.50 | 49 (20) / 46 (12) |
| competition | NYC area | +3.1% (-2.4 to +9.0) | -4.5% (-9.7 to +1.1) | -7.3% (-13.8 to -0.4), p = 0.04 | 66 (11) / 49 (4) |
| competition | Rest of CT + NY | +8.2% (+1.3 to +15.5) | +11.6% (+7.8 to +15.4) | +3.1% (-3.9 to +10.7), p = 0.39 | 50 (25) / 45 (7) |
| all_gyms | NYC area | -2.4% (-8.5 to +4.1) | +1.9% (-2.7 to +6.7) | +4.4% (-3.3 to +12.7), p = 0.27 | 59 (10) / 56 (5) |
| all_gyms | Rest of CT + NY | +8.7% (+2.3 to +15.6) | +11.0% (+6.0 to +16.2) | +2.1% (-5.2 to +9.9), p = 0.57 | 50 (26) / 45 (6) |

## group x month FE

| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |
|---|---|---|---|---|---|
| income | NYC area | -0.2% (-5.9 to +5.9) | +1.8% (-4.5 to +8.5) | +2.0% (-6.5 to +11.2), p = 0.66 | 67 (9) / 48 (6) |
| income | Rest of CT + NY | +10.2% (+3.1 to +17.9) | +5.2% (+0.5 to +10.1) | -4.6% (-11.9 to +3.3), p = 0.24 | 49 (20) / 46 (12) |
| competition | NYC area | +3.4% (-2.5 to +9.6) | -2.5% (-8.4 to +3.7) | -5.7% (-13.4 to +2.7), p = 0.17 | 66 (11) / 49 (4) |
| competition | Rest of CT + NY | +7.6% (-0.2 to +16.1) | +8.6% (+5.2 to +12.2) | +0.9% (-6.9 to +9.5), p = 0.82 | 50 (25) / 45 (7) |
| all_gyms | NYC area | -2.9% (-9.0 to +3.6) | +3.6% (-1.4 to +8.9) | +6.7% (-1.6 to +15.8), p = 0.11 | 59 (10) / 56 (5) |
| all_gyms | Rest of CT + NY | +8.8% (+2.1 to +15.9) | +7.6% (+2.2 to +13.3) | -1.1% (-8.7 to +7.1), p = 0.78 | 50 (26) / 45 (6) |

## control without Blink

| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |
|---|---|---|---|---|---|
| income | NYC area | -1.6% (-7.1 to +4.1) | +1.3% (-4.4 to +7.4) | +3.0% (-4.6 to +11.1), p = 0.44 | 67 (9) / 48 (6) |
| income | Rest of CT + NY | +11.0% (+4.8 to +17.7) | +8.1% (+2.1 to +14.5) | -2.6% (-10.0 to +5.4), p = 0.50 | 49 (20) / 46 (12) |
| competition | NYC area | +2.9% (-2.6 to +8.8) | -4.6% (-9.8 to +0.9) | -7.3% (-13.8 to -0.4), p = 0.04 | 66 (11) / 49 (4) |
| competition | Rest of CT + NY | +8.0% (+1.0 to +15.4) | +11.4% (+7.5 to +15.3) | +3.1% (-3.9 to +10.7), p = 0.39 | 50 (25) / 45 (7) |
| all_gyms | NYC area | -2.5% (-8.6 to +3.9) | +1.7% (-2.8 to +6.5) | +4.4% (-3.3 to +12.7), p = 0.27 | 59 (10) / 56 (5) |
| all_gyms | Rest of CT + NY | +8.5% (+2.0 to +15.5) | +10.8% (+5.7 to +16.2) | +2.1% (-5.2 to +9.9), p = 0.57 | 50 (26) / 45 (6) |

## NYC test window (Jan-Jun 2024)

| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |
|---|---|---|---|---|---|
| income | NYC area | -3.5% (-7.9 to +1.2) | -0.9% (-5.1 to +3.5) | +2.6% (-3.3 to +9.0), p = 0.38 | 58 (9) / 43 (6) |
| income | Rest of CT + NY | +11.9% (+5.5 to +18.7) | +9.0% (+2.9 to +15.4) | -2.6% (-10.0 to +5.4), p = 0.50 | 49 (20) / 46 (12) |
| competition | NYC area | +0.5% (-4.0 to +5.2) | -6.0% (-8.6 to -3.4) | -6.5% (-11.0 to -1.8), p = 0.01 | 57 (11) / 44 (4) |
| competition | Rest of CT + NY | +8.8% (+1.7 to +16.4) | +12.2% (+8.3 to +16.3) | +3.1% (-3.9 to +10.7), p = 0.39 | 50 (25) / 45 (7) |
| all_gyms | NYC area | -3.8% (-8.8 to +1.5) | -1.0% (-5.1 to +3.2) | +2.9% (-3.4 to +9.6), p = 0.37 | 50 (10) / 51 (5) |
| all_gyms | Rest of CT + NY | +9.4% (+2.8 to +16.5) | +11.7% (+6.5 to +17.2) | +2.1% (-5.2 to +9.9), p = 0.58 | 50 (26) / 45 (6) |

## without duplicate clubs

| Split | Region | Lower group | Higher group | Higher minus lower (p) | PF clubs (markets) |
|---|---|---|---|---|---|
| income | NYC area | -1.6% (-7.0 to +4.2) | +2.7% (-2.5 to +8.2) | +4.3% (-3.0 to +12.3), p = 0.25 | 67 (9) / 45 (6) |
| income | Rest of CT + NY | +9.8% (+5.6 to +14.2) | +8.1% (+2.2 to +14.4) | -1.5% (-7.9 to +5.3), p = 0.64 | 46 (20) / 46 (12) |
| competition | NYC area | +4.1% (-1.0 to +9.4) | -4.6% (-9.9 to +1.0) | -8.3% (-14.4 to -1.7), p = 0.02 | 63 (11) / 49 (4) |
| competition | Rest of CT + NY | +6.6% (+1.1 to +12.5) | +11.4% (+7.8 to +15.1) | +4.4% (-1.6 to +10.9), p = 0.15 | 47 (25) / 45 (7) |
| all_gyms | NYC area | -2.5% (-8.6 to +4.0) | +3.0% (-1.0 to +7.1) | +5.6% (-2.1 to +13.8), p = 0.15 | 59 (10) / 53 (5) |
| all_gyms | Rest of CT + NY | +6.9% (+1.7 to +12.4) | +11.4% (+7.0 to +15.9) | +4.2% (-2.0 to +10.7), p = 0.19 | 48 (26) / 44 (6) |

## Group cut-offs (median PF club in each region, Nov 2023)

- income, NYC area: higher = above $104,553
- income, Rest of CT + NY: higher = above $79,814
- competition, NYC area: higher = above 13
- competition, Rest of CT + NY: higher = above 1
- all_gyms, NYC area: higher = above 593
- all_gyms, Rest of CT + NY: higher = above 226
