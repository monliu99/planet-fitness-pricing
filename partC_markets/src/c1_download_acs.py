"""Part C, step 1: county income and adult population (ACS 5-year) and county shapes (TIGER) for CT and NY.

No API key needed. Reads the Census Bureau's bulk "table-based summary files" from www2.census.gov and keeps only
the CT + NY county rows while streaming (the national age table is ~200 MB; nothing large is saved).

Outputs (small, committed)
  partC_markets/aux/acs_county_year.parquet   county_fips_pr x acs_year: adult_pop, total_pop, median_income (+ MOE)
  partC_markets/aux/counties_ct_ny.parquet    county_fips_pr, county_name, state, geometry (GeoParquet, for maps)
Raw download (not committed): partC_markets/data/raw/tiger/

Since ACS 2022, Connecticut is reported by its 9 planning regions (09110-09190), not its 8 old counties, so the key
is `county_fips_pr`, the column every shared data file already has.

Run from the repo root:  uv run --project partC_markets partC_markets/src/c1_download_acs.py
"""

from pathlib import Path

import geopandas as gpd
import polars as pl
import requests

PART = Path(__file__).resolve().parents[1]
AUX, RAW = PART / "aux", PART / "data" / "raw"
STATES = {"09": "CT", "36": "NY"}
FIRST_YEAR = 2023  # project months start Feb 2023
LAST_TRY = 2026    # newest ACS 5-year vintage to look for (2025 is not out as of Dec 9, 2026)

SF_URL = ("https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/data/5YRData/"
          "acsdt5y{year}-{table}.dat")
COUNTY_ROW = tuple(f"0500000US{s}" for s in STATES)  # summary level 050 = county (CT: planning region)

# Adults = total population minus the under-18 cells of B01001 (male 003-006, female 027-030).
UNDER18 = [f"B01001_E{i:03d}" for i in (3, 4, 5, 6, 27, 28, 29, 30)]


def read_table(year: int, table: str) -> pl.DataFrame | None:
    """CT + NY county rows of one ACS 5-year table, or None if that vintage isn't published."""
    url = SF_URL.format(year=year, table=table.lower())
    with requests.get(url, stream=True, timeout=300) as r:
        if r.status_code != 200 or "html" in r.headers.get("content-type", ""):
            return None  # not released yet (Census answers with an HTML "Request Rejected" page)
        r.encoding = "utf-8"
        lines = r.iter_lines(chunk_size=1 << 20, decode_unicode=True)
        header = next(lines, "")
        if not header.startswith("GEO_ID|"):
            return None
        rows = [line.split("|") for line in lines if line.startswith(COUNTY_ROW)]
    cols = header.split("|")
    df = pl.DataFrame(rows, schema=cols, orient="row")
    num = [c for c in cols if c != "GEO_ID"]
    # Blank or negative codes (e.g. -666666666) mean "not available".
    df = df.with_columns(pl.col(num).cast(pl.Float64, strict=False))
    df = df.with_columns([pl.when(pl.col(c) < 0).then(None).otherwise(pl.col(c)).alias(c) for c in num])
    return df.with_columns(county_fips_pr=pl.col("GEO_ID").str.slice(-5)).drop("GEO_ID")


def fetch_acs(year: int) -> pl.DataFrame | None:
    income = read_table(year, "B19013")
    if income is None:
        return None
    age = read_table(year, "B01001")
    if age is None:
        raise SystemExit(f"ACS {year}: income table found but age table missing; rerun later.")
    return (
        income.join(age, on="county_fips_pr", how="full", coalesce=True, validate="1:1")
        .select(
            "county_fips_pr",
            acs_year=pl.lit(year),
            adult_pop=(pl.col("B01001_E001") - pl.sum_horizontal(UNDER18)).cast(pl.Int64),
            total_pop=pl.col("B01001_E001").cast(pl.Int64),
            median_income=pl.col("B19013_E001"),
            median_income_moe=pl.col("B19013_M001"),
        )
    )


def download_tiger(year: int) -> gpd.GeoDataFrame:
    name = f"cb_{year}_us_county_500k"
    zpath = RAW / "tiger" / f"{name}.zip"
    zpath.parent.mkdir(parents=True, exist_ok=True)
    if not zpath.exists():
        r = requests.get(f"https://www2.census.gov/geo/tiger/GENZ{year}/shp/{name}.zip", timeout=300)
        r.raise_for_status()
        zpath.write_bytes(r.content)
    gdf = gpd.read_file(f"zip://{zpath}")
    gdf = gdf[gdf["STATEFP"].isin(STATES)].copy()
    gdf["state"] = gdf["STATEFP"].map(STATES)
    gdf = gdf.rename(columns={"GEOID": "county_fips_pr", "NAMELSAD": "county_name"})
    return gdf[["county_fips_pr", "county_name", "state", "geometry"]].sort_values("county_fips_pr")


def main() -> None:
    AUX.mkdir(parents=True, exist_ok=True)
    frames = []
    for year in range(FIRST_YEAR, LAST_TRY + 1):
        df = fetch_acs(year)
        if df is None:
            print(f"ACS 5-year {year}: not published yet, skipping")
            continue
        print(f"ACS 5-year {year}: {df.height} counties")
        frames.append(df)
    if not frames:
        raise SystemExit("No ACS vintages found - check the internet connection.")
    acs = pl.concat(frames)

    # County shapes from the newest ACS year, so the codes line up (CT planning regions exist from 2022).
    shapes = download_tiger(int(acs["acs_year"].max()))
    shapes.to_parquet(AUX / "counties_ct_ny.parquet")
    names = pl.from_pandas(shapes[["county_fips_pr", "county_name", "state"]])

    # Checks: same 71 counties (9 CT planning regions + 62 NY counties) every year, and no missing values.
    expected = set(names["county_fips_pr"])
    for year, g in acs.group_by("acs_year"):
        got = set(g["county_fips_pr"])
        assert got == expected, f"ACS {year[0]}: counties differ from TIGER: {sorted(got ^ expected)}"
    missing = acs.filter(pl.any_horizontal(pl.col("adult_pop", "median_income").is_null()))
    assert missing.is_empty(), f"Missing ACS values:\n{missing}"

    acs = acs.join(names, on="county_fips_pr", how="left", validate="m:1").select(
        "county_fips_pr", "county_name", "state", "acs_year",
        "adult_pop", "total_pop", "median_income", "median_income_moe",
    ).sort("county_fips_pr", "acs_year")
    acs.write_parquet(AUX / "acs_county_year.parquet")
    print(f"Wrote {acs.height} rows ({len(expected)} counties x {len(frames)} vintages) -> "
          f"{(AUX / 'acs_county_year.parquet').relative_to(PART.parent)}")
    print(acs.group_by("acs_year").agg(
        pl.col("adult_pop").sum().alias("adults_ct_ny"),
        pl.col("median_income").median().alias("median_county_income"),
    ).sort("acs_year"))


if __name__ == "__main__":
    main()
