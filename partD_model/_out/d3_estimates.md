# Part D: logit and nested logit estimates

Built by `partD_model/src/d3_estimate.py` on `data/clean/estimation_panel.parquet`. y = ln(s_j) - ln(s_0) = -alpha price + sigma ln(s_j|g) + beta ln(clubs) + FE. Instrument for ln(s_j|g): other brands' clubs in the same nest and market. SEs clustered by market (county_fips_pr). * 10%, ** 5%, *** 1%.

| Col | Specification | alpha (per $) | sigma | beta ln(clubs) | First-stage F | N |
|---|---|---|---|---|---|---|
| 1 | Logit, OLS, no FE | 0.0046*** (0.0016) |  | 0.638*** (0.112) |  | 7,792 |
| 2 | Logit, OLS, brand + month FE | -0.0101** (0.0045) |  | 0.553*** (0.094) |  | 7,792 |
| 3 | Nested logit, OLS, brand + month FE | -0.0076* (0.0044) | 0.539*** (0.059) | 0.537*** (0.079) |  | 7,792 |
| 4 | Nested logit, 2SLS, brand + month FE (main) | -0.0087** (0.0039) | 0.298* (0.172) | 0.544*** (0.085) | 15.6 | 7,792 |
| 5 | (4) + brand x calendar-month FE (PF seasonality) | -0.0087** (0.0039) | 0.298* (0.172) | 0.544*** (0.085) | 15.6 | 7,792 |
| 6 | (4) with market x month FE (market size drops out) | -0.0086** (0.0043) | -0.199 (0.138) | 1.232*** (0.134) | 25.3 | 7,792 |
| 7 | (4) with brand x market FE | -0.0005 (0.0019) | -0.417* (0.220) | 1.283*** (0.200) | 11.8 | 7,792 |
| 8 | Logit, brand x month + brand x market FE (price: DiD-style) | -0.0004 (0.0018) |  | 0.978*** (0.148) |  | 7,792 |
| 9 | (8) + market x month FE | -0.0027* (0.0016) |  | 0.944*** (0.168) |  | 7,792 |
| R1 | (5), market size = 2 x adults | -0.0069** (0.0033) | 0.381*** (0.142) | 0.473*** (0.067) | 15.6 | 7,792 |
| R2 | (5), no low-confidence prices | -0.0125*** (0.0031) | 0.202 (0.226) | 0.497*** (0.089) | 13.9 | 6,118 |
| R3 | (5), plan's 8 chains only | -0.0133*** (0.0035) | 0.228 (0.185) | 0.519*** (0.100) | 22.9 | 6,043 |
| R4 | (5), price = PF Black Card-weighted average | -0.0084** (0.0040) | 0.298* (0.172) | 0.543*** (0.085) | 15.6 | 7,792 |
