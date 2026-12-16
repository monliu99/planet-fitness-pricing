"""Staged Advan Weekly Patterns Plus rows -> club x week and club x month panels (DuckDB).

Weeks straddle months, so monthly visits are built from VISITS_BY_DAY: each
day's visits go to its calendar month (falls back to visit_counts / 7 per day
if the daily array is missing).

Outputs (data/clean/):
    visits_club_month.parquet  club_id, brand, county_fips, county_fips_pr, nyc_dma, month, visits, ... (handoff to D)
    visits_club_week.parquet   same clubs, weekly (finer event-study option)
    fitness_pois_ct_ny.parquet one row per fitness POI incl. non-study gyms (handoff to C)
And a QA report in _out/b_qa_report.txt.

County codes: Advan's POI_CBG uses 2020 block groups, i.e. Connecticut's 8 old counties (09001-09015).
Since the 2022 vintage, Census/ACS publish CT by 9 planning regions (09110-09190) instead. county_fips
keeps Advan's code; county_fips_pr is the code to merge with 2022+ ACS (= county_fips outside CT). The
lookup is aux/geo/ct_tract_2020_to_2022.csv (CT tract codes did not change in 2022, only the county part).

nyc_dma: club is in the New York DMA (Nielsen: Fairfield CT + 14 NY counties; same list as Part A's
partA_prices/aux/regions.csv). PF charged $14.99 there from Dec 15, 2023 (market test, Q4 2023 call),
six months before the national $15, so b4 times the PF price change by this flag.

Usage:
    python3 src/b3_build_visits.py data/stage data/clean [--start 2023-01-01]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

# New York DMA by Advan's county_fips (old CT counties): Fairfield CT; Bronx, Dutchess, Kings, Nassau, New York,
# Orange, Putnam, Queens, Richmond, Rockland, Suffolk, Sullivan, Ulster, Westchester NY (Nielsen 2016 DMA list)
NYC_DMA = ("09001", "36005", "36027", "36047", "36059", "36061", "36071", "36079", "36081", "36085", "36087",
           "36103", "36105", "36111", "36119")

# First match wins. Run on lower(brand), then on lower(location_name), for
# fitness-NAICS POIs; for other NAICS only the unambiguous patterns (STRICT) are
# tried on BRAND, so "Lifetime Brands" or "Equinox Hotel" can't slip in.
# Unbranded POIs carry a category ("Gyms", "Fitness and Recreational Sports
# Centers") in BRAND and often in LOCATION_NAME too, so these patterns don't fire on them.
BRANDS = [
    ("Planet Fitness", r"planet fitness"),
    ("Crunch",         r"crunch fitness|^crunch\b"),
    ("Blink",          r"blink fitness"),
    ("Anytime",        r"anytime fitness"),
    ("LA Fitness",     r"\bl\.?a\.? fitness|esporta"),  # Esporta = LA Fitness's second banner
    ("Life Time",      r"\blife ?time\b"),
    ("Equinox",        r"\bequinox\b"),
    ("Orangetheory",   r"orange ?theory"),
    # Not in the plan's chain list; budget/mid gyms found unmatched in real CT/NY data (Dec 7).
    # Fitness NAICS only (not in STRICT), matching what b2 stages for every month.
    ("Retro Fitness",  r"retro fitness"),
    ("NYSC",           r"new york sports club|town sports international"),
    ("Edge Fitness",   r"\bedge fitness"),
    ("Snap Fitness",   r"snap fitness"),
    ("Gold's Gym",     r"gold.?s gym"),
]
FITNESS_NAICS = ("713940", "611620")
NOT_GYMS = r"life ?time (living|work)"  # Life Time's apartments / coworking, not clubs


STRICT = {"Planet Fitness", "Blink", "Anytime", "LA Fitness", "Orangetheory"}


def q(b: str) -> str:
    """Brand name as the inside of a SQL string literal."""
    return b.replace("'", "''")


def brand_case(col: str, strict: bool = False) -> str:
    whens = " ".join(f"WHEN regexp_matches({col}, '{rx}') THEN '{q(b)}'"
                     for b, rx in BRANDS if not strict or b in STRICT)
    return f"CASE {whens} END"


def table_str(rel: duckdb.DuckDBPyRelation) -> str:
    rows = [rel.columns] + [["" if x is None else str(x) for x in r] for r in rel.fetchall()]
    w = [max(len(str(r[i])) for r in rows) for i in range(len(rows[0]))]
    return "\n".join("  ".join(str(x).rjust(w[i]) for i, x in enumerate(r)) for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage_dir")
    ap.add_argument("clean_dir")
    ap.add_argument("--start", default="2023-01-01")
    ap.add_argument("--qa", default="_out/b_qa_report.txt")
    a = ap.parse_args()
    clean = Path(a.clean_dir)
    clean.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW stage AS SELECT * FROM read_parquet('{a.stage_dir}/*.parquet', union_by_name=true)")
    cols = {r[0] for r in con.execute("DESCRIBE stage").fetchall()}

    def opt(c: str, t: str = "DOUBLE") -> str:
        return f"TRY_CAST({c} AS {t})" if c in cols else f"NULL::{t}"

    club_id = ("coalesce(CAST(persistent_id_store AS VARCHAR), CAST(id_store AS VARCHAR))"
               if "persistent_id_store" in cols else "CAST(id_store AS VARCHAR)")
    is_fit = f"CAST(naics_code AS VARCHAR) IN {FITNESS_NAICS}"
    brand_lc = "lower(coalesce(CAST(brand AS VARCHAR), ''))"

    # ---- club x week (deduped), brand-tagged ----------------------------------
    con.execute(f"""
    CREATE TABLE wk AS
    SELECT * EXCLUDE (rn) FROM (
        SELECT *, row_number() OVER (PARTITION BY club_id, week_start ORDER BY src_file DESC) AS rn
        FROM (
            SELECT {club_id} AS club_id,
                   CAST(substr(CAST(date_range_start AS VARCHAR), 1, 10) AS DATE) AS week_start,
                   location_name, {opt('street_address', 'VARCHAR')} AS street_address,
                   {opt('city', 'VARCHAR')} AS city, region AS state,
                   {opt('postal_code', 'VARCHAR')} AS postal_code,
                   {opt('latitude')} AS lat, {opt('longitude')} AS lon,
                   CAST(naics_code AS VARCHAR) AS naics_code, {is_fit} AS is_fitness_naics,
                   lpad(regexp_replace(CAST(poi_cbg AS VARCHAR), '\\.0$', ''), 12, '0') AS cbg,
                   {opt('open_date', 'DATE')} AS open_date, {opt('close_date', 'DATE')} AS close_date,
                   TRY_CAST(visit_counts AS DOUBLE) AS visits,
                   {opt('visitor_counts')} AS visitors,
                   {opt('visits_by_day', 'VARCHAR')} AS visits_by_day,
                   {opt('median_dwell')} AS median_dwell,
                   CASE WHEN regexp_matches(lower(coalesce(location_name, '')), '{NOT_GYMS}') THEN NULL
                        WHEN {is_fit}
                        THEN coalesce({brand_case(brand_lc)}, {brand_case("lower(location_name)")})
                        ELSE {brand_case(brand_lc, strict=True)} END AS brand,
                   src_file
            FROM stage
        )
    ) WHERE rn = 1 AND week_start >= DATE '{a.start}' - 6
    """)
    con.execute("""ALTER TABLE wk ADD COLUMN county_fips VARCHAR;
                   UPDATE wk SET county_fips = CASE WHEN cbg ~ '^[0-9]{12}$' THEN substr(cbg, 1, 5) END""")
    xwalk = Path(__file__).resolve().parents[1] / "aux/geo/ct_tract_2020_to_2022.csv"
    con.execute(f"""ALTER TABLE wk ADD COLUMN county_fips_pr VARCHAR;
                    UPDATE wk SET county_fips_pr = CASE WHEN county_fips LIKE '09%' THEN x.county_fips_pr
                                                        ELSE wk.county_fips END
                    FROM (SELECT * FROM read_csv('{xwalk}', all_varchar = true)) x
                    WHERE substr(wk.cbg, 1, 11) = x.tract_2020 OR wk.county_fips NOT LIKE '09%'""")

    # ---- one club per location ----------------------------------------------------
    # Advan gives a POI a new id when it is rebranded (10 Esporta -> LA Fitness clubs, Aug 2024) and
    # sometimes keeps two POIs for one building with the same visitors counted twice. Same brand +
    # street address + city: a later id starting within 5 weeks of an earlier id's end is the same
    # club (renumbered to the later id; the handover month's partial days add up); an id whose span
    # lies inside a longer one's is a duplicate POI (dropped). Equal spans = distinct POIs, kept.
    con.execute("""
    CREATE TABLE span AS
    SELECT club_id, arg_max(brand, week_start) AS brand, arg_max(location_name, week_start) AS location_name,
           lower(regexp_replace(coalesce(arg_max(street_address, week_start), ''), '[^A-Za-z0-9]', '', 'g'))
               || '|' || lower(coalesce(arg_max(city, week_start), '')) AS loc,
           min(week_start) AS fw, max(week_start) AS lw
    FROM wk WHERE brand IS NOT NULL GROUP BY club_id""")
    con.execute("""
    CREATE TABLE dup AS
    SELECT DISTINCT y.club_id, y.brand, y.location_name, y.loc, y.fw, y.lw, x.club_id AS kept_id
    FROM span x JOIN span y USING (brand, loc)
    WHERE x.club_id <> y.club_id AND NOT starts_with(loc, '|')
      AND y.fw >= x.fw AND y.lw <= x.lw AND y.lw - y.fw < x.lw - x.fw""")
    con.execute("""
    CREATE TABLE renum AS
    SELECT x.club_id AS old_id, arg_min(y.club_id, y.fw) AS new_id, any_value(x.brand) AS brand,
           any_value(x.location_name) AS old_name, any_value(x.loc) AS loc, any_value(x.lw) AS old_last_week
    FROM span x JOIN span y USING (brand, loc)
    WHERE x.club_id <> y.club_id AND NOT starts_with(loc, '|')
      AND y.fw > x.fw AND y.lw > x.lw AND y.fw >= x.lw - 35
      AND x.club_id NOT IN (SELECT club_id FROM dup) AND y.club_id NOT IN (SELECT club_id FROM dup)
    GROUP BY x.club_id""")
    con.execute("DELETE FROM wk WHERE club_id IN (SELECT club_id FROM dup)")
    for _ in range(5):  # follow chains a -> b -> c
        if not con.execute("UPDATE wk SET club_id = r.new_id FROM renum r WHERE wk.club_id = r.old_id").fetchone()[0]:
            break

    # ---- daily allocation -> calendar months -----------------------------------
    con.execute(f"""
    CREATE TABLE mo AS
    WITH d AS (
        SELECT club_id, week_start, unnest(vbd) AS v, unnest(range(len(vbd))) AS i
        FROM (SELECT club_id, week_start,
                     coalesce(TRY_CAST(visits_by_day AS DOUBLE[]),
                              list_resize([visits / 7.0], 7, visits / 7.0)) AS vbd
              FROM wk WHERE brand IS NOT NULL)
    )
    SELECT club_id, month, sum(v) AS visits, count(DISTINCT day) AS days_observed
    FROM (SELECT club_id, week_start + CAST(i AS INTEGER) AS day, v,
                 date_trunc('month', week_start + CAST(i AS INTEGER))::DATE AS month FROM d)
    WHERE month >= DATE '{a.start}'
    GROUP BY club_id, month
    """)

    con.execute(f"""
    CREATE TABLE club AS
        SELECT club_id, arg_max(brand, week_start) AS brand, arg_max(county_fips, week_start) AS county_fips,
               arg_max(county_fips_pr, week_start) AS county_fips_pr,
               coalesce(arg_max(county_fips, week_start) IN {NYC_DMA}, false) AS nyc_dma,
               arg_max(state, week_start) AS state, arg_max(city, week_start) AS city,
               arg_max(location_name, week_start) AS location_name,
               arg_max(street_address, week_start) AS street_address,
               arg_max(postal_code, week_start) AS postal_code,
               arg_max(lat, week_start) AS lat, arg_max(lon, week_start) AS lon,
               arg_max(naics_code, week_start) AS naics_code,
               arg_max(open_date, week_start) AS open_date, arg_max(close_date, week_start) AS close_date
        FROM wk GROUP BY club_id""")

    con.execute(f"""
    COPY (
        SELECT m.club_id, c.brand, c.county_fips, c.county_fips_pr, c.nyc_dma, m.month, m.visits, m.days_observed,
               m.days_observed = day(last_day(m.month)) AS full_month,
               c.state, c.city, c.location_name, c.street_address, c.postal_code, c.lat, c.lon,
               c.open_date, c.close_date,
               count(*) FILTER (m.days_observed = day(last_day(m.month))) OVER (PARTITION BY m.club_id) AS n_full_months,
               min(m.month) OVER (PARTITION BY m.club_id) AS first_month,
               max(m.month) OVER (PARTITION BY m.club_id) AS last_month
        FROM mo m JOIN club c USING (club_id)
        WHERE c.brand IS NOT NULL
        ORDER BY c.brand, m.club_id, m.month
    ) TO '{clean / 'visits_club_month.parquet'}' (FORMAT parquet)
    """)
    con.execute(f"""
    COPY (
        SELECT w.club_id, c.brand, c.county_fips, c.county_fips_pr, c.nyc_dma, w.week_start, sum(w.visits) AS visits,
               sum(w.visitors) AS visitors, avg(w.median_dwell) AS median_dwell  -- renumbered ids can share a week
        FROM wk w JOIN club c USING (club_id)
        WHERE c.brand IS NOT NULL AND w.week_start >= DATE '{a.start}'
        GROUP BY ALL
        ORDER BY c.brand, w.club_id, w.week_start
    ) TO '{clean / 'visits_club_week.parquet'}' (FORMAT parquet)
    """)
    con.execute(f"""
    COPY (
        SELECT c.* REPLACE (coalesce(c.brand, 'Other') AS brand), s.* EXCLUDE (club_id)
        FROM club c JOIN (
            SELECT club_id, min(week_start) AS first_week, max(week_start) AS last_week,
                   count(*) AS n_weeks, avg(visits) AS mean_weekly_visits
            FROM wk GROUP BY club_id) s USING (club_id)
        WHERE c.naics_code IN {FITNESS_NAICS} OR c.brand IS NOT NULL
        ORDER BY c.brand, c.state, c.county_fips
    ) TO '{clean / 'fitness_pois_ct_ny.parquet'}' (FORMAT parquet)
    """)

    # ---- QA report ------------------------------------------------------------
    v = f"read_parquet('{clean / 'visits_club_month.parquet'}')"
    n_full = con.execute(f"SELECT count(DISTINCT month) FROM {v} WHERE full_month").fetchone()[0]
    per_brand = ", ".join("count(*) FILTER (brand = '" + q(b) + "') AS \"" + b + "\"" for b, _ in BRANDS)
    sections = {
        "Clubs, rows and visits by brand x state (full months only)": f"""
            SELECT brand, state, count(DISTINCT club_id) AS clubs, count(*) AS club_months,
                   round(median(visits)) AS med_monthly_visits,
                   round(avg((n_full_months = {n_full})::INT) * 100) AS pct_rows_balanced
            FROM {v} WHERE full_month GROUP BY ALL ORDER BY brand, state""",
        "Months covered (full_month = false rows are partial; panel-wide partial months listed)": f"""
            SELECT min(month) AS first_month, max(month) AS last_month,
                   count(DISTINCT month) FILTER (full_month) AS n_full_months,
                   round(avg((NOT full_month)::INT) * 100, 2) AS pct_rows_partial,
                   (SELECT list(month ORDER BY month) FROM (SELECT month FROM {v} GROUP BY month
                                                          HAVING avg(full_month::INT) < 0.5)) AS partial_months
            FROM {v}""",
        "Clubs observed per month (watch for panel jumps)": f"""
            SELECT month, {per_brand} FROM {v} GROUP BY month ORDER BY month""",
        "Advan re-ids merged (same brand + address, consecutive) and duplicate POIs dropped": """
            SELECT 'renumbered' AS what, brand, old_name AS location_name, loc, old_id AS club_id, new_id AS now_id
            FROM renum
            UNION ALL
            SELECT 'duplicate dropped', brand, location_name, loc, club_id, kept_id FROM dup
            ORDER BY what, brand, loc""",
        "Club entries/exits inside the window (openings/closures, e.g. Blink 2024)": f"""
            SELECT brand,
                   count(DISTINCT club_id) FILTER (first_month > (SELECT min(month) FROM {v})) AS entered,
                   count(DISTINCT club_id) FILTER (last_month < (SELECT max(month) FILTER (full_month) FROM {v})) AS exited,
                   count(DISTINCT club_id) FILTER (close_date < DATE '2038-01-01') AS advan_close_date_set
            FROM {v} GROUP BY brand ORDER BY brand""",
        "Missing county / zero visits": f"""
            SELECT count(*) FILTER (county_fips IS NULL) AS no_county,
                   count(*) FILTER (county_fips_pr IS NULL) AS no_county_pr,
                   count(*) FILTER (visits = 0 OR visits IS NULL) AS zero_or_null_visits,
                   count(*) AS n_rows FROM {v}""",
        "Daily array vs weekly total (ratio should be ~1)": """
            SELECT round(sum(list_sum(TRY_CAST(visits_by_day AS DOUBLE[]))) / sum(visits), 3) AS ratio,
                   count(*) FILTER (visits_by_day IS NULL) AS weeks_missing_daily FROM wk WHERE brand IS NOT NULL""",
        "Weekly visitor floor (Advan bottom-codes small POIs; high shares = noisy club)": """
            SELECT brand, min(visitors) AS min_weekly_visitors,
                   round(avg((visitors = (SELECT min(visitors) FROM wk))::INT) * 100, 1) AS pct_weeks_at_floor
            FROM wk WHERE brand IS NOT NULL GROUP BY brand ORDER BY brand""",
        "Unmatched fitness POIs: most common names (check for chains we missed)": f"""
            SELECT lower(location_name) AS location_name, count(DISTINCT club_id) AS clubs FROM club
            WHERE brand IS NULL AND naics_code IN {FITNESS_NAICS} GROUP BY 1 ORDER BY 2 DESC LIMIT 30""",
        "Matched clubs whose name doesn't look like the brand (possible false matches)": """
            SELECT brand, location_name, count(*) AS clubs FROM club
            WHERE brand IS NOT NULL AND NOT regexp_matches(lower(location_name),
                  'planet|crunch|blink|anytime|fitness|life ?time|equinox|orange|esporta|sports club|gold')
            GROUP BY ALL ORDER BY clubs DESC LIMIT 25""",
    }
    out = [f"== {t} ==\n{table_str(con.sql(q))}" for t, q in sections.items()]
    Path(a.qa).parent.mkdir(parents=True, exist_ok=True)
    Path(a.qa).write_text("\n\n".join(out) + "\n")
    print("\n\n".join(out))


if __name__ == "__main__":
    main()
