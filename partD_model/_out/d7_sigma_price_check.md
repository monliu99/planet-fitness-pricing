# Part D: sigma and diversion don't depend on the price coefficient

Built by `partD_model/src/d7_sigma_price_check.py`. The main nested logit has a wrong-sign price coefficient (price endogeneity). Alpha cancels out of the diversion ratios, and re-estimating sigma with price handled differently leaves it, and the diversion split, essentially unchanged. Same 2SLS as d3 column 4; diversion as in d4.

| Specification | sigma (SE) | alpha (per $) | First-stage F | No chain gym | Other budget chains | Premium chains |
|---|---|---|---|---|---|---|
| Main nested logit (d3 col 4): price in, brand + month FE | 0.298 (0.172) | -0.0087 | 15.6 | 69.3% | 17.6% | 13.0% |
| Price dropped (alpha = 0) | 0.278 (0.172) |  | 15.4 | 70.0% | 16.8% | 13.2% |
| Alpha fixed at the DiD-style estimate (d3 col 8, -0.0004) | 0.279 (0.171) |  | 15.4 | 70.0% | 16.8% | 13.2% |
| Price in, brand x month FE (absorb brand-wide price changes) | 0.304 (0.171) | -0.0112 | 15.9 | 69.2% | 17.9% | 13.0% |
