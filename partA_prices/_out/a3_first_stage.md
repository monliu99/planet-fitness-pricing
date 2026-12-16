# Instrument and price-variation check (issue #5)

Run on Holly's `estimation_panel.parquet` (7,792 market x brand x month rows, 51 markets) with her own loader and estimator, so the specifications match `partD_model/_out/d3_estimates.md` exactly. Script: `partA_prices/src/a3_first_stage.py`. Standard errors are clustered by market.

**Summary:** Brand fixed effects absorb almost all of the price variation (96% in logs). Most of what is left is chains charging different prices in different markets (Crunch, Orangetheory, Life Time, Snap), not Planet Fitness's increase. Chains likely charge more where demand is stronger, which is why the price coefficient has the wrong sign with brand FE. Once brand x market levels are absorbed, it is about zero, which matches the event study.

**Instrument:** The rival-club instrument has the expected sign and passes the usual strength test in Holly's main column. But the range of sigma the data allow is wide and includes 0 (the plain logit), so the split of PF's lost members between other budget chains and no gym is uncertain.

## 1. Price variation left after fixed effects

| FE | R-squared, price ($) | Residual SD ($) | PF share of what's left | R-squared, ln(price) | Residual SD (log) | PF share of what's left (log) |
|---|---|---|---|---|---|---|
| brand | 0.976 | 11.63 | 1% | 0.958 | 0.196 | 25% |
| brand + month | 0.977 | 11.41 | 0% | 0.963 | 0.186 | 14% |
| brand x market | 0.993 | 6.32 | 4% | 0.987 | 0.110 | 78% |
| brand x market + month | 0.994 | 5.93 | 1% | 0.991 | 0.093 | 57% |
| brand x month + brand x market (Holly col 8) | 0.999 | 2.03 | 4% | 0.998 | 0.039 | 72% |

After brand FE, the dollar variation that is left comes mostly from Life Time 41%, Orangetheory 35%, Snap Fitness 11%; in logs, from Crunch 39%, Planet Fitness 25%, Orangetheory 15%. Within each brand, the table below splits that variation into differences across markets (e.g., a chain charging more in NYC than in CT) and changes over time.

| Brand | Share of within-brand variation ($) | Across markets | Over time | Share (log) | Across markets (log) | Over time (log) |
|---|---|---|---|---|---|---|
| Crunch | 3% | 96% | 4% | 39% | 98% | 2% |
| Planet Fitness | 1% | 2% | 98% | 25% | 2% | 98% |
| Orangetheory | 35% | 96% | 4% | 15% | 92% | 8% |
| Snap Fitness | 11% | 100% | 0% | 14% | 100% | 0% |
| Edge Fitness | 0% | 0% | 100% | 3% | 0% | 100% |
| Life Time | 41% | 56% | 44% | 2% | 61% | 39% |
| NYSC | 2% | 0% | 100% | 1% | 0% | 100% |
| LA Fitness | 0% | 100% | 0% | 1% | 100% | 0% |
| Equinox | 7% | 0% | 100% | 0% | 0% | 100% |
| Blink | 0% | 1% | 99% | 0% | 1% | 99% |
| Gold's Gym | 0% | 18% | 82% | 0% | 18% | 82% |
| Anytime | 0% | – | – | 0% | – | – |
| Retro Fitness | 0% | – | – | 0% | – | – |

Planet Fitness carries 1% of the within-brand dollar variation and 25% in logs, almost all of it over time (the $10 to $15 change). The six months when the New York area paid $14.99 and the rest paid $10 add only a little across markets. "–" marks chains whose price never varies.

## 2. Price coefficient across fixed effects

alpha is the price effect per dollar (positive = demand falls when price rises). Logit: OLS of `y` on price and ln(clubs). Nested logit: 2SLS with `ln_s_jg` instrumented by rival clubs in the same nest.

| FE | Logit alpha | Nested logit alpha | sigma | First-stage F |
|---|---|---|---|---|
| none | 0.0046*** (0.0016) | 0.0033** (0.0014) | 0.321*** (0.122) | 20.3 |
| brand | -0.0080* (0.0046) | -0.0066* (0.0039) | 0.292* (0.173) | 15.6 |
| brand + month (Holly cols 2, 4) | -0.0101** (0.0045) | -0.0087** (0.0039) | 0.298* (0.172) | 15.6 |
| brand + month + PF x calendar month | -0.0101** (0.0045) | -0.0087** (0.0039) | 0.298* (0.172) | 15.6 |
| brand x calendar month + month (Holly col 5) | -0.0101** (0.0045) | -0.0087** (0.0039) | 0.298* (0.172) | 15.6 |
| brand x market + month (Holly col 7) | -0.0004 (0.0018) | -0.0005 (0.0019) | -0.417* (0.220) | 11.8 |
| brand x month + brand x market (Holly col 8) | -0.0004 (0.0018) | -0.0007 (0.0029) | -0.469** (0.208) (diagnostic only) | 13.1 |

Without FE, alpha is positive (the right sign), mostly because the cheapest chains have the most members. With brand FE it turns negative (the wrong sign), since within a brand, prices are higher where the chain is doing well. For example, Crunch charges $24.99 in NY and $9.99 in CT, Orangetheory charges more in NYC than in Stamford, and PF raised its price while its visits were growing. Adding PF x calendar-month FE doesn't move it (-0.0087 both ways), so PF's seasonal swings are not what drives the sign.

Once brand x market levels are absorbed (Holly's cols 7 and 8), alpha is about zero. That is the same answer as the event study: no detectable drop in demand from the price increase. Col 8 in the nested logit is shown for completeness only, since its instrument has little variation left after those FE.

## 3. First stage under Holly's FE

First stage: `ln_s_jg` on rival clubs in the same nest and market, plus price and ln(clubs), with the same FE as Holly's column. More rival clubs in the nest should lower a brand's within-nest share, so the coefficient should be negative. "Check" is my independent version (explicit FE dummies and my own clustered variance, same degrees-of-freedom rule as `d_iv.fit`). The Anderson-Rubin set lists the values of sigma the data do not reject at 5% (F critical value 4.03 with 51 market clusters), and it stays valid even if the instrument is weak.

| Col | FE | First stage (SE) | F | Check: coef, F | sigma 2SLS (SE) | Anderson-Rubin set for sigma |
|---|---|---|---|---|---|---|
| 4 | brand + month | -0.0597 (0.0151) | 15.6 | -0.0597, 15.6 | 0.298 (0.172) | [-0.24, 0.59] |
| 5 | brand_calmonth + month | -0.0597 (0.0151) | 15.6 | -0.0597, 15.6 | 0.298 (0.172) | [-0.24, 0.59] |
| 6 | brand + market_month | -0.0585 (0.0116) | 25.3 | -0.0585, 25.3 | -0.199 (0.138) | [-0.61, 0.02] |
| 7 | brand_market + month | -0.0777 (0.0226) | 11.8 | -0.0777, 11.8 | -0.417 (0.220) | [-1.35, -0.11] |

The independent check reproduces Holly's first-stage coefficients and F statistics. In her main column (4), the instrument has the expected sign and F = 15.6, above the usual rule of thumb of 10. The Anderson-Rubin set for sigma is [-0.24, 0.59], which is 0 to about 0.6 within the range the model allows (0 to 1).

So the data can't rule out the plain logit (sigma = 0). Reporting diversion at sigma = 0 and at the upper bound, as Holly's d4 does, is the right way to show the range. In columns 6 and 7, sigma comes out negative, outside the range the model allows, so those columns say little about nesting.

## What this means for the deck

- The price coefficient is identified only by a few chain-wide changes and PF's timing; in every specification that holds brand x market levels fixed it is about zero. Present it as an upper bound on price sensitivity (Holly's slide 8 does), not as a point estimate.
- The rival-club instrument works in the main specification, but sigma, and with it the share of lost PF members who go to other budget chains, is only loosely pinned down. Show it as a range.
- Column 5 matching column 4 is not a bug: the brand x calendar-month FE is applied (156 groups), it just doesn't move the estimates, because the price changes are permanent steps that are unrelated to the calendar month.
