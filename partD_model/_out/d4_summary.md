# Part D: Planet Fitness price sensitivity and diversion

Built by `partD_model/src/d4_diversion.py`. Window: Oct 2025 - Sep 2026, PF markets weighted by PF members. sigma from column 4 of `d3_estimates.md` (0.298, SE 0.172); alpha from column 8 (-0.0004 per $, SE 0.0018).

## Where PF's lost members go (diversion ratios, share of members PF loses to a price rise)

| Destination | Plain logit (sigma = 0) | Nested logit (sigma = 0.30) | Nested logit, sigma at 95% CI upper bound (0.63) | Nested logit (sigma = 0.30), market = 2 x adults |
|---|---|---|---|---|
| No chain gym | 77.9% | 69.3% | 54.8% | 80.1% |
| Other budget chains | 6.9% | 17.6% | 35.8% | 13.9% |
| Premium chains | 15.1% | 13.0% | 9.4% | 6.0% |

By brand (main nested logit):

| Brand | Nest | Diversion |
|---|---|---|
| Crunch | budget | 6.7% |
| LA Fitness | premium | 6.3% |
| Blink | budget | 4.4% |
| Edge Fitness | budget | 3.3% |
| Retro Fitness | budget | 3.2% |
| Gold's Gym | premium | 1.7% |
| Orangetheory | premium | 1.5% |
| Life Time | premium | 1.4% |
| Equinox | premium | 0.8% |
| NYSC | premium | 0.6% |
| Anytime | premium | 0.6% |
| Snap Fitness | premium | 0.2% |

New Haven (South Central CT, Sep 2026), main nested logit: No chain gym 68%, Edge Fitness 26%, Crunch 3%, LA Fitness 2%, Orangetheory 1%, Anytime 1%

## PF own-price elasticity

At PF's average price over the window ($15.00) and the nested logit shares (D = 0.99):

| alpha | Source | PF elasticity | Members after $10 -> $15 |
|---|---|---|---|
| -0.0004 | point estimate (col 8) | 0.006 | +0.2% |
| 0.0032 | 95% CI bound (most price-sensitive) | -0.048 | -1.6% |

alpha <= 0 means no detectable price sensitivity; the CI bound is the largest sensitivity the data allow. Caveat: `price` is the new-member Classic price; existing members kept $10 and most PF members are on Black Card, so this is the response of total visits to the advertised price.
