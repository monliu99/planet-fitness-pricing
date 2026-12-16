# Robustness: drop Advan duplicate clubs (Part D list)

Part D found 62 clubs listed twice in Advan (an old generic POI, e.g. "Planet Fitness, Inc.", plus a newer
"Planet Fitness - Peekskill, NY" one, both active the whole period): `partD_model/_out/d1_duplicate_clubs.csv`,
rows with `keep == False`. 61 of them are in the Part B estimation panel (6 PF: 3 NYC DMA, 3 rest; 55 competitors).

    python src/b4_event_study.py --drop ../partD_model/_out/d1_duplicate_clubs.csv --out _out/dedup

Panel: 701 clubs (204 PF) instead of 760 (210 PF). DiD, % change in PF visits vs competitors [95% CI]:

| spec | term | slides (all clubs) | duplicates dropped |
|---|---|---|---|
| baseline | NYC DMA (Jan 2024) | -0.2 [-3.7, +3.4] | +0.1 [-3.3, +3.7] |
| baseline | DMA test window Jan-Jun 2024 | -1.6 [-4.7, +1.6] | -1.0 [-3.9, +2.1] |
| baseline | rest of CT + NY (Jul 2024) | +9.8 [+5.9, +13.8] | +8.9 [+5.7, +12.3] |
| baseline | all PF | +3.8 [+1.1, +6.6] | +3.7 [+1.2, +6.3] |
| SEs clustered by county | all PF | +3.8 [+0.2, +7.5] | +3.7 [+0.3, +7.2] |
| county x month FE | all PF | +2.7 [-0.3, +5.7] | +3.1 [+0.2, +6.2] |

Every spec moves by about 1 point or less; the DMA leads shrink a little (k = -1: -9.3% -> -6.5%) and the rest
cohort's pre-trend is unchanged. Conclusion unchanged: no detectable drop in PF visits after the $15 price.
Full tables: `b_did_table.csv`, `b_event_study_coefs.csv`; log: `../logs/b4_dedup_run.log`.
