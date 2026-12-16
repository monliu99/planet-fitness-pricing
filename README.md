# Planet Fitness raised its price by 50%. Did members walk away?

Final project for MGT 634 Empirical Strategy with AI at Yale SOM, presented December 15, 2026, by
[Mo Liu](https://github.com/monliu99), [Coley Smith](https://github.com/coleydans),
[Izzy Goldstein](https://github.com/Isabelleg123), [Holly Briffa](https://github.com/hbriffa) and
[Elena Schiefele](https://github.com/eschiefele).

**Question.** In 2024 Planet Fitness (PF) raised its Classic membership from $10 to $15 for new members. How
price-sensitive is demand for budget gyms, and where do the members PF loses go? We use Advan foot traffic for gyms
in Connecticut and New York (2023–2026), chain prices from archived websites and earnings calls, SEC filings and ACS
market data.

**Answer.** A 50% price rise cost PF few members, and few went to rivals:

- The largest drop in PF's visits relative to rival gyms that the data allow is under 5% (event study, slides 4–5).
- The only dip was in NYC's four boroughs, where Blink and Crunch are close by: −7.3 points vs. the suburbs (slide 6).
- PF could lose at most 1.6% of members from $10 → $15 (nested logit, slides 7–9).
- Of the members PF does lose, 18% go to other budget chains; most stop using a chain gym (slide 9).

## Start here

| File | What it is |
|---|---|
| `partE_deck/_out/final_deck.pptx` | The presentation (11 slides + 1 backup), with speaker notes |
| `project_idea.md`, `project_plan.md` | The question, data sources, roles and model decisions |
| `data/clean/` | Cleaned data shared by all parts (table below; the Advan-based files are not in this copy) |
| `TEAM_WORKFLOW.md`, `TIMELINE.md` | How the five of us split the work across branches, pull requests and handover dates |
| `partA_prices/` … `partE_deck/` | One folder per role: `src/` code, `tests/`, `_out/` results and slides, `aux/` inputs |

## Who did what, and where each slide comes from

| Role | Person | Slides | Code → results |
|---|---|---|---|
| A. Prices and context | Mo Liu | 2–3 | `partA_prices/src/a0`–`a4` → `partA_prices/_out/` (prices, visits-per-member factors, instrument check) |
| B. Foot traffic and event study | Coley Smith | 4–5 | `partB_visits/src/b1`–`b3` (Advan pull on Yale's cluster), `b4_event_study.py` → `partB_visits/_out/` (incl. `dedup/` robustness) |
| C. Markets and heterogeneity | Izzy Goldstein | 6, 10 | `partC_markets/src/c1`–`c4` → `partC_markets/_out/` |
| D. Demand model (nested logit) | Holly Briffa | 7–9 | `partD_model/src/d1`–`d7` → `partD_model/_out/` (`d3_estimates.md`: all specifications; `d4_summary.md`: diversion and elasticity; `d7_sigma_price_check.md`: σ robustness) |
| E. Deck | Elena Schiefele | 1, 11 | `partE_deck/src/e1`, `e2` merge every part's slides → `partE_deck/_out/final_deck.pptx` |

Each part's notes (`HANDOFF*.md`, `PLAN*.md`, `APPROACH_partB.md`) explain its method, checks and decisions in more
detail.

## Data (`data/clean/`)

| File | One row per | Made by |
|---|---|---|
| `visits_club_month.parquet`, `visits_club_week.parquet` | club × month / week: Advan visits, 766 clubs of 13 chains | B |
| `fitness_pois_ct_ny.parquet` | gym location in CT + NY, incl. independents | B |
| `prices_chain_month.parquet` | chain × county × month: base price, segment, top tier, promotions, source URL | A |
| `visits_to_members.csv`, `chain_counts.csv`, `pf_black_card_share.csv` | visits per member; PF and Life Time members and clubs; Black Card share (SEC filings) | A |
| `market_county_month.parquet`, `gym_counts_brand_month.parquet` | county × month: adults, income, gym counts; open clubs by chain | C |
| `estimation_panel.parquet` | market × chain × month (7,792 rows): shares, prices, instruments | D |

**Not included in this copy:** the Advan Weekly Patterns Plus data is licensed through Yale's Dewey access, so this
public copy leaves out the raw data (about 10 GB per month) and every file built from it: the club visits, gym
locations, gym counts, market file and estimation panel above. The price file, the filings-based files and all
results, charts and slides are included.

## Rerunning

Without the Advan files, this copy reruns Part A's price file (`a0`, `a1`) and its tests; the other steps need
Dewey access to rebuild the data first.

Python 3.11+. Parts C and D are [uv](https://docs.astral.sh/uv/) projects (`pyproject.toml` + `uv.lock`); run from
this folder:

```bash
# Part A: prices and visit factors (pandas, pyarrow, pytest)
python partA_prices/src/a0_curate_spells.py
python partA_prices/src/a1_build_prices.py
python partA_prices/src/a2_visit_factors.py
pytest partA_prices/tests

# Part B: event study from data/clean (pandas, numpy, scipy, matplotlib).
# The Advan pull (b1-b3, slurm/pull_advan.sbatch) needs Dewey access on Yale's cluster.
python partB_visits/src/b4_event_study.py

# Part C: markets and heterogeneity
uv run --project partC_markets partC_markets/src/c2_build_markets.py
uv run --project partC_markets partC_markets/src/c3_heterogeneity.py

# Part D: demand model
uv run --project partD_model partD_model/src/d1_build_panel.py       # estimation panel
uv run --project partD_model partD_model/src/d2_sim_check.py         # estimator on 200 simulated datasets
uv run --project partD_model partD_model/src/d3_estimate.py          # logit / nested logit, all specifications
uv run --project partD_model partD_model/src/d4_diversion.py         # diversion and PF elasticity
uv run --project partD_model partD_model/src/d7_sigma_price_check.py # sigma vs the price coefficient
uv run --project partD_model pytest partD_model/tests

# Part E: rebuild the deck (python-pptx, lxml)
python partE_deck/src/e1_merge_deck.py
python partE_deck/src/e2_finish_deck.py
```

Slides were drawn with pptxgenjs (`*_slides.js`, Node) and python-pptx (`c4_slides.py`).

**Windows note:** `partA_prices/aux/`, `partB_visits/aux/` and `partC_markets/aux/` are input folders. `aux` is a
reserved name on Windows, so Windows' built-in unzip may skip them; 7-Zip or macOS extracts them fine.

## How we used AI

AI use was required. We scoped the questions; Claude Code (and an Antigravity reviewer for Part A) helped specify
methods, write code and check results. Every result was checked by a test, simulated data or a teammate. Prompt logs
and decisions are in `partA_prices/AI_LOG.md`, `partB_visits/HANDOFF.md`, `partC_markets/AI_LOG.md` and
`partD_model/_out/D_slides_7_8_draft.md`; slide 10 summarizes them.
