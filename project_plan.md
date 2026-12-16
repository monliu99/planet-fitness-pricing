# Project Plan: Price Sensitivity of Budget Gym Demand (Planet Fitness)

*Light version: 8-day sprint starting at the team meeting, sized for a team that is also finishing other classes (~8–10 hours per person total). Roles are labeled A–E; assign names at the meeting.*

| Milestone | When |
|---|---|
| Team meeting | **Mon Dec 7** |
| Advan go/no-go | **End of Tue Dec 8** |
| Data frozen: one merged panel | **End of Thu Dec 10** |
| Go/no-go on maps (optional) | **End of Sat Dec 12** |
| Results frozen | **End of Sun Dec 13** |
| Slides done + one dry run | **Mon Dec 14** |
| Presentation | **Tue Dec 15** |

---

## 1. Scope: three results, one region

**The big simplification: study one region, not the whole US.** Use **Connecticut + New York** (or the Northeast if the sample is too small). This one change:
- shrinks the Advan extraction from national to a few thousand locations (minutes on the HPC, not hours),
- cuts brand matching and competitor-price collection to a short list of chains,
- ties into the New Haven vs. Stratford Black Card prices example and the 2023 NY $14.99 test market.

**We deliver three results:**
1. **Event study / DiD (centerpiece):** Did PF foot traffic fall relative to nearby competitors after the June 2024 increase ($10 → $15)? Club and month fixed effects.
2. **Where was the drop biggest?** One regression interacting the DiD with (a) below/above-median county income and (b) number of budget competitors. Presented as a table plus one bar chart. If time, also maps.
3. **Nested logit (budget vs. premium) with IV:** price sensitivity, nesting parameter, and **diversion ratios** ("where do lost customers go"). Diversion ratios come straight out of the model, so they answer the "lost customers" question at no extra cost.

**Cut entirely (mention once on a "next steps" slide):**
- Wayback scraping of club-level price histories → use the known national price timeline
- Constant-elasticity regression, synthetic control, ML forecast, 2023 test-store analysis
- Profit-maximizing price counterfactual and consumer surplus
- Robustness variants (3 nests, radius markets, alternative instruments)

---

## 2. Decisions already made (confirm at the meeting; don't re-debate)

| Decision | Default |
|---|---|
| Region | Connecticut + New York |
| Market | County × month |
| Products | Gym chain within a county |
| Chains | PF, Crunch, Blink, Anytime, LA Fitness, Life Time, Equinox, Orangetheory (keep whatever Advan matches cleanly; drop the rest) |
| Nests | **Budget** = base price ≤ $25/mo; **Premium** = everything else |
| Prices | National PF Classic Card timeline; competitor base prices hand-collected (one spreadsheet, ~8 rows) |
| Visits → members | Premium: 13 visits/member/month (Life Time). Budget: calibrate PF so implied members per club match the 10-K average |
| Outside option | No gym; market size = county adult population (ACS) |
| Instrument | Number of rival clubs in the same nest in the county (for within-nest share); the June 2024 national price change (for price) |
| Window | Jan 2023 – latest available month |

---

## 3. Roles and workload

Each person owns one piece. The three heavier roles (B, C, D) are balanced by A and E covering slides and integration.

| Person | Data (Dec 7–10) | Analysis (Dec 11–13) | Slides (Dec 14) | Est. hours |
|---|---|---|---|---|
| **A – Prices & context** | Price spreadsheet (PF timeline + ~8 competitor prices, with sources); 10-K member/club counts | Help D with instrument/first-stage checks | Background, natural experiment, data assumptions | ~7 |
| **B – Foot traffic** | Advan extraction for CT + NY on the HPC; brand matching → `visits_club_month.parquet` | Event study + DiD, event-study figure | Event-study results | ~10 |
| **C – Markets & heterogeneity** | ACS county income + adult pop; club → county; competitor counts → `market_county_month.parquet`; download county shapefile (Census TIGER) in case maps happen | Heterogeneity regression + bar chart; **if time:** county maps of the PF-vs-competitor drop (geopandas) | Where the drop was biggest | ~8 (+2 if maps) |
| **D – Demand model** | Nested logit code tested on simulated data; merge into `estimation_panel.parquet` | Logit → nested logit with IV; diversion ratios | Model, estimates, diversion | ~10 |
| **E – Integration & deck** | Shared repo/folder; descriptive trend plot (PF vs. competitors) | Summary-stats table; assemble results | Owns the deck, title + takeaways, runs the dry run | ~7 |

---

## 4. Day-by-day

### Mon Dec 7: Meeting (30 minutes)
- 15 min: assign A–E, confirm Section 2 defaults, agree on file columns (Section 5).
- 15 min: B tries Dewey/Advan access on the spot (critical path). E creates the shared repo/folder and shares access. Everyone leaves knowing their first task for Tuesday.

### Tue Dec 8 – Thu Dec 10: Data
- **Tue Dec 8:** B pulls the CT + NY Advan extract; A builds the price sheet; C pulls ACS (+ county shapefile); D writes model code on simulated data; E sets up the repo + trend plot. **End of Tue: Advan go/no-go.**
- **Wed Dec 9 – Thu Dec 10:** B finishes brand matching; C assigns clubs to counties; D merges everything into one panel (`validate=` on every merge, row counts logged). **End of Thu Dec 10: data freeze.**

### Fri Dec 11 – Sun Dec 13: Analysis
- B: event study. C: heterogeneity. D: nested logit + diversion. A: helps D. E: summary table, starts the deck.
- **End of Sat Dec 12: maps go/no-go.** C makes maps only if the heterogeneity regression and bar chart are already done. Otherwise maps move to "next steps."
- **End of Sun Dec 13: results freeze.** No new specifications or maps after this.

### Mon Dec 14: Slides
- Each person drafts their 2 slides by midday; E assembles; one timed dry run in the evening (30 min).

### Tue Dec 15: Present.

### Fallbacks
- **No Advan by end of Tue Dec 8:** drop the event study. Present the nested logit calibrated to national shares from the 10-K, plus a before/after comparison of PF national members and revenue per club around June 2024. Data from A, C, and D carries over.
- **Nested logit fails by Sun Dec 13 midday:** present plain logit, and show the weak first stage as a finding.

---

## 5. Handoff files

| File | Owner | Key columns |
|---|---|---|
| `prices_chain_month.parquet` | A | brand, month, base_price, nest, source |
| `visits_club_month.parquet` | B | club_id, brand, county_fips, month, visits |
| `market_county_month.parquet` | C | county_fips, month, adult_pop, median_income, n_budget_clubs, n_premium_clubs |
| `estimation_panel.parquet` | D | county_fips, month, brand, nest, members, share, within_nest_share, price, instruments |

Repo layout: `src/`, `aux/`, `data/raw/`, `data/clean/`, `_out/`, `utils.py`. Advan work runs on the HPC; everything else can run on laptops.

Git workflow: everyone works on their own branch and hands over through a pull request into `main`; nobody commits to `main` directly. Rules in `TEAM_WORKFLOW.md`.

---

## 6. Presentation outline (10 slides, 2 per person)

1. Title & question (E)
2. PF background + June 2024 price change as a natural experiment (A)
3. Data & key assumptions: Advan, prices, visits → members, CT + NY region (A)
4. PF vs. competitor visit trends (B)
5. **Event study: June 2024 increase** (B)
6. Where was the drop biggest? Income & competition; county map if made (C)
7. Nested logit setup: nests, outside option, instruments (D)
8. **Estimates + where lost customers go (diversion)** (D)
9. How we used AI + limitations (C)
10. Takeaways for a manager + next steps (E)

---

## 7. Class concepts still covered

| Class topic | Where it's used |
|---|---|
| HPC, Slurm, data pipelines | Advan extraction; repo layout |
| Merging, DuckDB/Polars, summarizing data | Advan processing; validated merges; summary-stats table |
| Graphics | Event-study figure, trend plot, heterogeneity bar chart; county maps with geopandas if time |
| Regression with fixed effects | Club and month fixed effects |
| DiD / event study | June 2024 increase, PF vs. competitors |
| Endogeneity, IV, 2SLS | Instruments for price and within-nest share; first-stage F |
| Logit & nested logit | Main demand model and diversion ratios |
| AI tools | Prompt log in the repo; "how we used AI" slide |

---

## 8. Main skills each role leans on

**A – Prices & context**
- **Research and sourcing:** finding and checking competitor prices, the PF price history, and 10-K figures, and recording where each number came from.
- **Economic reasoning:** helping D check whether the instruments work, which takes understanding of endogeneity and IV more than coding.
- **Storytelling:** slides on the background, the natural experiment, and the data assumptions.

**B – Foot traffic**
- **Large-scale data engineering:** the HPC, Slurm jobs, and DuckDB or Polars on large Advan files.
- **Data cleaning:** matching messy brand names, handling outliers and missing data.
- **Regression with fixed effects:** the event study and DiD, plus making the event-study chart readable.

**C – Markets & heterogeneity**
- **Merging and geographic data:** Census downloads, assigning clubs to counties, and counting competitors.
- **Regression with interaction terms:** showing how the effect differs by income and competition.
- **Graphics:** the bar chart, and county maps with geopandas if there's time.

**D – Demand model**
- **Econometric modeling:** logit and nested logit, inverting market shares into a regression, and 2SLS.
- **Simulation and testing:** checking that the code recovers known parameters on simulated data before using real data.
- **Careful merging:** combining everyone's files into one panel and validating each merge.

This is the most technically demanding role.

**E – Integration & deck**
- **Project coordination:** setting up the shared repo and folders, keeping to the deadlines, and running the dry run.
- **Descriptive analysis and charts:** the trend plot and summary-statistics table.
- **Presentation design:** making 10 slides by five people read as one story and pulling out takeaways for a manager.

**Matching people to roles:** give D to whoever is strongest at econometrics and B to whoever is most comfortable on the HPC. These two roles are the hardest to pick up quickly. A and E suit people who are stronger at writing, organizing, and presenting than at coding.
