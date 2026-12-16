# Part D: simulation check of the nested logit estimator

Built by `partD_model/src/d2_sim_check.py`. 200 simulated panels shaped like the real one (51 markets x 44 months, 13 brands in 2 nests; one draw has 8,096 rows, mean inside share 15%). Persistent brand-market quality shocks make the within-nest share endogenous. Regression: y = -alpha price + sigma ln(s_j|g) + beta ln(clubs) + brand FE + month FE; SEs clustered by market.

| Estimator | Parameter | True | Mean estimate | Bias | SD across draws | Mean SE | 95% CI coverage |
|---|---|---|---|---|---|---|---|
| OLS | alpha | 0.03 | 0.0275 | -0.0025 | 0.0029 | 0.0028 | 80% |
| OLS | sigma | 0.6 | 0.6855 | +0.0855 | 0.0180 | 0.0160 | 0% |
| OLS | beta_clubs | 0.8 | 0.7140 | -0.0860 | 0.0488 | 0.0435 | 52% |
| 2SLS | alpha | 0.03 | 0.0304 | +0.0004 | 0.0029 | 0.0029 | 96% |
| 2SLS | sigma | 0.6 | 0.5995 | -0.0005 | 0.0321 | 0.0274 | 90% |
| 2SLS | beta_clubs | 0.8 | 0.8001 | +0.0001 | 0.0555 | 0.0479 | 90% |

First-stage F (rival clubs in the nest, cluster-robust): median 62, min 21.
