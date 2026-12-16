# Part B: Collecting the foot-traffic data (Advan via Dewey)

**Goal:** `data/clean/visits_club_month.parquet` with one row per club and month (club_id, brand, county_fips, month, visits) for PF and its competitors in CT and NY, Jan 2023 to the latest month. It must be ready by the end of Tue Dec 8 so the team can make the go/no-go call.

This isn't web scraping. Advan foot-traffic data is licensed, and the only legitimate source is Yale's **Dewey Data** subscription, so we download it through Dewey's API. Nothing on the course share (`/gpfs/project/esai_2026/data`) contains Advan data. I checked.

## Critical path, in order

| # | Step | Who / where | Time |
|---|---|---|---|
| 0 | ~~Register at app.deweydata.io~~ **Done Dec 7.** Your account has Yale's Advan access (checked via Dewey's MCP API). The API key is in `~/.dewey_key` (chmod 600). | — | — |
| 1 | Dataset: **Advan → Foot Traffic / Weekly Patterns Plus** (slug `weekly-patterns-plus`). Yale has *no* Monthly Patterns; weekly is fine, and `b3` rolls days up to calendar months. National data is 1.12 TB of Parquet, weekly partitions on `DATE_RANGE_START`, running 2017-01-02 to 2026-10-19. | Browser | 5 min |
| 2 | **Customize, then Add to Project.** (1) Filters: `REGION` = CT, NY; `NAICS_CODE` = 713940 (+ 611620 if multi-select); and DATE_RANGE_START ≥ 2023-01-01 if offered. (2) Columns: ID_STORE, PERSISTENT_ID_STORE, PERSISTENT_ID, TICKER, LOCATION_NAME, BRAND, STREET_ADDRESS, CITY, REGION, POSTAL_CODE, LATITUDE, LONGITUDE, NAICS_CODE, SUB_CATEGORY, POI_CBG, OPEN_DATE, CLOSE_DATE, DATE_RANGE_START, DATE_RANGE_END, VISIT_COUNTS, VISITOR_COUNTS, VISITS_BY_DAY, MEDIAN_DWELL, DISTANCE_FROM_HOME, RELATED_SAME_WEEK_BRAND. Drop the other CBG/hourly JSON columns. Limit: 2 customizations per day. (3) Open the project, go to **Get Data → Bulk API** and copy the **project id `prj_…`**. | Browser | 15 min |
| 3 | Run the pull (below). | HPC login node | Mostly waiting |
| 4 | Read `_out/b_qa_report.txt` and fix brand regexes if needed (checks below). | | 30–60 min |

If the web app refuses the filter, add the **unfiltered** Weekly Patterns Plus to a project and use `MODE=national`. The job then downloads one month of weekly files, filters them to CT/NY, deletes the raw files and moves on. It is resumable, so if it hits the 4 h Slurm limit, just resubmit. Expect roughly 10 GB per month of national data, with only the kept columns.

## Commands (from `~/pf_gym` on the login node)

```bash
cd ~/pf_gym
export DEWEY_API_KEY=$(cat ~/.dewey_key)    # keep it out of files/notebooks
python3 src/b1_dewey_download.py prj_XXXX --meta-only    # size, partition column, date range
python3 src/b1_dewey_download.py prj_XXXX --sample --out data/raw/advan_sample
python3 -c "import duckdb; print(duckdb.sql(\"DESCRIBE SELECT * FROM 'data/raw/advan_sample/*'\"))"   # confirm column names

sbatch --export=ALL,PROJECT=prj_XXXX slurm/pull_advan.sbatch               # filtered project
sbatch --export=ALL,PROJECT=prj_XXXX,MODE=national slurm/pull_advan.sbatch # unfiltered fallback
tail -f _out/logs/advan_pull_*.log
```

The scripts need only `/usr/bin/python3` plus the `duckdb` already installed in your `~/.local`, with no pandas or extra installs. Dewey's own `deweypy` client needs Python 3.12–3.13, which the cluster doesn't have, so `b1` calls the same API endpoints using only the standard library. I tested `b1` against the live API (a bad key gets a clean 401 message) and ran `b2`/`b3` end to end on synthetic Advan-style files (`_test/`).

## What the pipeline does

- **`src/b1_dewey_download.py`** lists the project's files (optionally by date partition), downloads them resumably and writes a `_manifest.json` that records which vintage we pulled.
- **`src/b2_stage_advan.py`** keeps CT/NY rows that are NAICS 713940/611620 *or* match a study-chain name, saving one parquet per raw file. Column names are matched case-insensitively.
- **`src/b3_build_visits.py`**:
  - **Club id:** `PERSISTENT_ID_STORE`, which survives M&A. This matters for Blink, which PureGym bought out of bankruptcy.
  - **Brand matching:** Advan's `BRAND` first, then the location name, for gym-NAICS POIs only. Unbranded POIs carry their NAICS description in `BRAND`. This drops "Equinox Hotel," "Lifetime Mattress" and the like.
  - **Weekly to monthly:** each day in `VISITS_BY_DAY` goes to its calendar month. `days_observed`/`full_month` flag partial months: Oct 2026 is partial, so drop it.
  - **County FIPS:** first 5 digits of `POI_CBG`.
  - **Outputs:**
    - `visits_club_month.parquet`: the handoff to D.
    - `visits_club_week.parquet`: a weekly version for a sharper event study.
    - `fitness_pois_ct_ny.parquet`: all gyms including independents and YMCAs, the handoff to **C** for competitor counts.
    - `_out/b_qa_report.txt`.
- **Note:** `VISIT_COUNTS` is already Advan's *scaled* estimate of total visits, not a raw device count. Small POIs are bottom-coded (many weeks sit exactly at a floor such as 519 visitors), and the QA report shows how often each brand sits at the floor.

## QA checks before declaring the data frozen

1. **Club counts look right.** Compare Advan PF clubs in CT/NY with PF's club locator (planetfitness.com/clubs). A quick manual count is the one place a small scrape would help, and it's optional. Expect Advan to catch most but not all clubs.
2. **Unmatched-names list.** Look for chains we missed (e.g. "Crunch Fit", "Retro Fitness", "YouFit"). Add them to `BRANDS` in `b3` and rerun `b3` only (seconds).
3. **Clubs observed per month.** Watch for sudden jumps. Those are Advan panel or POI changes, not demand.
4. **Entries and exits.** Many exits for one brand mean closures (see Blink below).

## Things to flag to the team

- **CT county codes changed.** For 2022+ data the Census replaced CT's 8 counties (09001–09015) with 9 planning regions (09110–09190). Advan's `poi_cbg` and C's ACS pull must use the **same** vintage, or every CT merge silently fails. Agree on this with C on Tuesday.
- **Blink Fitness went bankrupt in Aug 2024 and closed clubs, mostly in NY**, right after PF's June 2024 increase. Closures push members to nearby gyms, including PF, which biases the DiD. For the event study, use a balanced panel (clubs open the whole window) and show the result with Blink dropped from the control group.
- **Advan's device panel changes over time.** Use log(visits) with club and month fixed effects, since the PF-vs-competitor comparison absorbs region-wide panel swings. For robustness, the small `weekly-patterns-home-panel-summary` dataset (panel size by state/week) can be pulled the same way.
- **Grandfathering** (confirm with A). If the $15 price applied only to *new* members, the effect builds slowly through new joins. The event study should show a gradual rather than a sharp drop, so allow 6–12 post-period leads/lags.
- **Bonus data:** Yale also has Advan **Spend Patterns** (card-spend by brand/store, 90 GB national). PF spend before and after June 2024 would be a strong complement to visits, for D or a next-steps slide.
- **One vintage.** Pull all months in one go, because Advan restates history, and the manifest records which pull we used.

## Fallback (from the plan)

If there's no Dewey/Advan access by the end of Tue Dec 8, drop the event study. B's time then goes to helping D, and `fitness_pois` can't be built, so C counts competitors from another source.
