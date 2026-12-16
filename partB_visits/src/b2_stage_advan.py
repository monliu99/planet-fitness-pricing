"""Filter raw Advan Weekly Patterns Plus files to CT + NY fitness POIs (DuckDB).

One staged parquet per raw file, so a national pull can be processed and
deleted week by week (MODE=national in slurm/pull_advan.sbatch). Keeps every
fitness POI (NAICS 713940 / 611620) plus anything whose brand or name matches a
study chain, so Role C can count competitor clubs from the same file.

Usage:
    python3 src/b2_stage_advan.py data/raw/advan data/stage [--delete-raw] [--states CT,NY | ALL]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

STATES = ("CT", "NY")
FITNESS_NAICS = ("713940", "611620")  # fitness centers; sports & recreation instruction (boutique studios)
CHAIN_RX = (r"(?i)planet fitness|crunch|blink fitness|anytime fitness|la fitness|"
            r"life ?time|equinox|orange ?theory")

# Weekly Patterns Plus names (Dewey, Dec 2026); keep whichever exist.
WANT = ["id_store", "persistent_id_store", "persistent_id", "ticker", "location_name", "brand",
        "street_address", "city", "region", "postal_code", "latitude", "longitude", "naics_code",
        "sub_category", "poi_cbg", "open_date", "close_date", "date_range_start", "date_range_end",
        "visit_counts", "visitor_counts", "visits_by_day", "median_dwell", "distance_from_home",
        "related_same_week_brand"]


def reader(path: Path) -> str:
    p = str(path).replace("'", "''")
    if ".parquet" in path.name:
        return f"read_parquet('{p}')"
    return f"read_csv('{p}', header=true, all_varchar=true, sample_size=-1)"


def stage_file(con: duckdb.DuckDBPyConnection, src: Path, dst: Path, states: tuple[str, ...] | None = STATES) -> int:
    cols = {r[0].lower(): r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {reader(src)}").fetchall()}
    missing = [c for c in ("id_store", "region", "date_range_start", "visit_counts") if c not in cols]
    if missing:
        raise SystemExit(f"{src.name}: missing required columns {missing}; have {sorted(cols)}")
    keep = ", ".join(f'"{cols[c]}" AS {c}' for c in WANT if c in cols)
    naics = (f'CAST("{cols["naics_code"]}" AS VARCHAR) IN {FITNESS_NAICS}' if "naics_code" in cols else "FALSE")
    name = " || ' ' || ".join(f'coalesce(CAST("{cols[c]}" AS VARCHAR), \'\')'
                              for c in ("brand", "location_name") if c in cols) or "''"
    in_states = (f'"{cols["region"]}" IN (' + ", ".join(f"'{x}'" for x in states) + ")") if states else "TRUE"
    tmp = dst.with_suffix(".tmp")
    con.execute(f"""
        COPY (
            SELECT {keep}, '{src.name}' AS src_file
            FROM {reader(src)}
            WHERE {in_states}
              AND ({naics} OR regexp_matches({name}, '{CHAIN_RX}'))
        ) TO '{tmp}' (FORMAT parquet)
    """)
    tmp.rename(dst)
    return con.execute(f"SELECT count(*) FROM read_parquet('{dst}')").fetchone()[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_dir")
    ap.add_argument("stage_dir")
    ap.add_argument("--delete-raw", action="store_true", help="remove each raw file after staging")
    ap.add_argument("--states", default=",".join(STATES), help="comma list of REGION codes, or ALL (tests only)")
    a = ap.parse_args()
    states = None if a.states.upper() == "ALL" else tuple(x.strip().upper() for x in a.states.split(","))
    raw, stage = Path(a.raw_dir), Path(a.stage_dir)
    stage.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in raw.iterdir() if p.name.endswith((".csv", ".csv.gz", ".parquet", ".parquet.gz")))
    con = duckdb.connect()
    con.execute("SET preserve_insertion_order=false")
    for i, src in enumerate(files, 1):
        dst = stage / (src.name.split(".")[0] + ".parquet")
        if dst.exists():
            print(f"[{i}/{len(files)}] skip {src.name}")
        else:
            n = stage_file(con, src, dst, states)
            print(f"[{i}/{len(files)}] {src.name}: {n:,} fitness/chain rows")
        if a.delete_raw:
            src.unlink()


if __name__ == "__main__":
    main()
