"""Part D, step 1: merge everyone's files into the estimation panel.

One row per market x brand x month, where market = county_fips_pr (CT planning region, NY county).
Run from the repo root:  uv run --project partD_model partD_model/src/d1_build_panel.py

Inputs (data/clean/): visits_club_month (B), prices_chain_month + visits_to_members (A),
market_county_month + gym_counts_brand_month (C).
Outputs: data/clean/estimation_panel.parquet, partD_model/_out/d1_build_log.txt, partD_model/_out/d1_panel_summary.md
"""

import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "partD_model" / "_out"

# Same treatment timing as Part B and Mo's price file: first full month at the new PF price.
PF_POST_DMA = date(2024, 1, 1)   # $14.99 in the NYC DMA from Dec 15, 2023
PF_POST_REST = date(2024, 7, 1)  # $15 everywhere else from Jun 28, 2024

# Advan often has two POIs for one club (an older "Planet Fitness, Inc." POI and a newer "Planet Fitness - Peekskill, NY"
# one), both active at once. Same-brand POIs closer than this are treated as one club; set to 0 to turn off.
DEDUPE_METERS = 80

log_lines: list[str] = []


def log(msg: str) -> None:
    print(msg)
    log_lines.append(msg)


def load() -> dict[str, pd.DataFrame]:
    files = {
        "visits": "visits_club_month.parquet",
        "prices": "prices_chain_month.parquet",
        "market": "market_county_month.parquet",
        "brand_counts": "gym_counts_brand_month.parquet",
    }
    data = {k: pd.read_parquet(CLEAN / f) for k, f in files.items()}
    data["factors"] = pd.read_csv(CLEAN / "visits_to_members.csv")
    for k, df in data.items():
        log(f"read {k}: {len(df):,} rows")
    return data


ADDRESS_WORDS = {"n": "north", "s": "south", "e": "east", "w": "west", "dr": "drive", "st": "street",
                 "ave": "avenue", "av": "avenue", "rd": "road", "blvd": "boulevard", "tpke": "turnpike",
                 "hwy": "highway", "pkwy": "parkway", "ln": "lane", "rte": "route", "rt": "route"}


def normalize_address(address) -> str:
    """Lower case, spell out abbreviations, drop suite/unit/floor parts."""
    a = re.sub(r"[^a-z0-9 ]", " ", str(address).lower() if address is not None else "")
    a = re.split(r"\b(?:ste|suite|unit|fl|floor)\b", a)[0]
    return " ".join(ADDRESS_WORDS.get(w, w) for w in a.split())


def find_duplicates(v: pd.DataFrame, meters: float) -> pd.DataFrame:
    """Group same-brand POIs within `meters` of each other into one location and pick one POI to keep.

    Kept POI: the one with the most full months; ties go to the POI whose median visits are closest (in logs) to
    its brand's median club, i.e. the most typical one. The others are dropped for every month.
    """
    clubs = v.groupby("club_id").agg(
        brand=("brand", "first"), name=("location_name", "first"), address=("street_address", "first"),
        city=("city", "first"), lat=("lat", "first"), lon=("lon", "first"),
        n_full=("full_month", "sum"), med_visits=("visits", "median")).reset_index()
    brand_med = clubs.groupby("brand")["med_visits"].transform("median")
    clubs["typicality"] = -np.abs(np.log(clubs["med_visits"].clip(lower=1)) - np.log(brand_med))

    parent = {c: c for c in clubs["club_id"]}

    def find(c):
        while parent[c] != c:
            parent[c] = parent[parent[c]]
            c = parent[c]
        return c

    for _, g in clubs.groupby("brand"):
        lat, lon, ids = g["lat"].to_numpy(), g["lon"].to_numpy(), g["club_id"].to_numpy()
        dy = (lat[:, None] - lat[None, :]) * 111_000
        dx = (lon[:, None] - lon[None, :]) * 111_000 * np.cos(np.radians(lat.mean()))
        close = np.argwhere(np.triu(np.hypot(dx, dy) < meters, k=1))
        for i, j in close:
            parent[find(ids[i])] = find(ids[j])
    # Same brand and same street address ("1 N Galleria Dr" = "1 North Galleria Drive"), even if the pins are apart
    clubs["addr_norm"] = clubs["address"].map(normalize_address)
    for _, g in clubs[clubs["addr_norm"] != ""].groupby(["brand", "addr_norm"]):
        ids = g["club_id"].to_numpy()
        for other in ids[1:]:
            parent[find(other)] = find(ids[0])

    clubs["location"] = clubs["club_id"].map(find)
    clubs["n_pois"] = clubs.groupby("location")["club_id"].transform("size")
    clubs = clubs.sort_values(["location", "n_full", "typicality"], ascending=[True, False, False])
    clubs["keep"] = ~clubs.duplicated("location")
    return clubs[clubs["n_pois"] > 1].drop(columns=["typicality", "addr_norm"])


def club_month(data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Club-month rows with price and members (prices must be merged here, before aggregating)."""
    v = data["visits"]
    if DEDUPE_METERS > 0:
        dups = find_duplicates(v, DEDUPE_METERS)
        drop = dups.loc[~dups["keep"], "club_id"]
        OUT.mkdir(exist_ok=True)
        dups.to_csv(OUT / "d1_duplicate_clubs.csv", index=False)
        log(f"duplicate POIs (same brand within {DEDUPE_METERS} m or same street address): {dups.location.nunique()} locations with "
            f"{len(dups)} POIs; dropping {len(drop)} POIs "
            f"({', '.join(f'{b} {n}' for b, n in dups.loc[~dups.keep, 'brand'].value_counts().items())}); "
            f"list in _out/d1_duplicate_clubs.csv")
        v = v[~v["club_id"].isin(drop)]
    v = v[v["full_month"]].copy()
    log(f"visits, full months only: {len(v):,} club-months, {v.club_id.nunique()} clubs, "
        f"{v.month.nunique()} months ({min(v.month)} to {max(v.month)})")

    price_cols = ["brand", "county_fips", "month", "nest", "base_price", "upper_price",
                  "promo_price", "promo_days", "confidence", "price_region"]
    c = v.merge(data["prices"][price_cols], on=["brand", "county_fips", "month"],
                how="left", validate="m:1")
    n_missing = c["base_price"].isna().sum()
    log(f"merge prices (brand, county_fips, month; m:1): {len(c):,} rows, {n_missing} without a price")
    assert n_missing == 0, "every club-month must have a price"

    f = data["factors"]
    f = f[f["row"] == "year"][["nest", "year", "visits_per_member"]].astype({"year": int})
    c["year"] = pd.to_datetime(c["month"]).dt.year
    c = c.merge(f, on=["nest", "year"], how="left", validate="m:1")
    assert c["visits_per_member"].notna().all(), "every nest-year must have a factor"
    c["members"] = c["visits"] / c["visits_per_member"]
    log(f"merge visits-to-members factors (nest, year; row == 'year'): {len(c):,} rows")

    is_pf = c["brand"].eq("Planet Fitness")
    c["pf_post"] = is_pf & np.where(c["nyc_dma"], c["month"] >= PF_POST_DMA, c["month"] >= PF_POST_REST)
    c["low_conf"] = c["confidence"].eq("low")
    return c


def aggregate(c: pd.DataFrame) -> pd.DataFrame:
    """Club-month -> market (county_fips_pr) x brand x month. Prices are visit-weighted means."""
    c = c.assign(
        w_price=c["base_price"] * c["visits"],
        w_upper=c["upper_price"] * c["visits"],
        w_upper_n=c["upper_price"].notna() * c["visits"],
        w_dma=c["nyc_dma"] * c["visits"],
        w_post=c["pf_post"] * c["visits"],
        w_low=c["low_conf"] * c["visits"],
    )
    g = c.groupby(["county_fips_pr", "brand", "month"], as_index=False).agg(
        state=("state", "first"),
        nest=("nest", "first"),
        n_nests=("nest", "nunique"),
        n_clubs_visits=("club_id", "nunique"),
        visits=("visits", "sum"),
        members=("members", "sum"),
        w_price=("w_price", "sum"),
        w_upper=("w_upper", "sum"),
        w_upper_n=("w_upper_n", "sum"),
        w_dma=("w_dma", "sum"),
        w_post=("w_post", "sum"),
        w_low=("w_low", "sum"),
        promo_price=("promo_price", "min"),
        promo_days=("promo_days", "max"),
        low_conf_price=("low_conf", "any"),
    )
    assert (g["n_nests"] == 1).all(), "a brand must have one nest"
    g["price"] = g["w_price"] / g["visits"]
    g["upper_price"] = (g["w_upper"] / g["w_upper_n"]).where(g["w_upper_n"] > 0)
    g["nyc_dma_share"] = g["w_dma"] / g["visits"]
    g["pf_post"] = g["w_post"] / g["visits"]  # share of the brand's visits from clubs already at the new PF price
    g["low_conf_share"] = g["w_low"] / g["visits"]
    g = g.drop(columns=[col for col in g if col.startswith("w_")] + ["n_nests"])
    log(f"aggregate to market x brand x month: {len(g):,} rows, {g.county_fips_pr.nunique()} markets, "
        f"{g.brand.nunique()} brands")
    return g


def add_markets(g: pd.DataFrame, data: dict[str, pd.DataFrame]) -> pd.DataFrame:
    n0 = len(g)
    p = g.merge(data["market"].drop(columns=["state"]), on=["county_fips_pr", "month"],
                how="left", validate="m:1")
    assert len(p) == n0 and p["adult_pop"].notna().all(), "every market-month must be in Izzy's file"
    log(f"merge market_county_month (county_fips_pr, month; m:1): {len(p):,} rows, all matched")

    bc = data["brand_counts"][["county_fips_pr", "month", "brand", "n_clubs"]].rename(
        columns={"n_clubs": "n_clubs_open_c"})
    p = p.merge(bc, on=["county_fips_pr", "month", "brand"], how="left", validate="1:1")
    log(f"merge gym_counts_brand_month (county_fips_pr, month, brand; 1:1): {len(p):,} rows, "
        f"{p['n_clubs_open_c'].isna().sum()} without an open-club count")

    # Own and rival club counts from the de-duplicated clubs with visits (Izzy's counts include duplicate POIs;
    # kept as n_clubs_open_c and n_budget_clubs / n_premium_clubs for reference).
    p["n_clubs"] = p["n_clubs_visits"]
    nest_clubs = p.groupby(["county_fips_pr", "month", "nest"])["n_clubs"].transform("sum")
    mkt_clubs = p.groupby(["county_fips_pr", "month"])["n_clubs"].transform("sum")
    p["n_rival_same_nest"] = nest_clubs - p["n_clubs"]
    p["n_rival_other_nest"] = mkt_clubs - nest_clubs
    p["n_rival_brands_same_nest"] = p.groupby(["county_fips_pr", "month", "nest"])["brand"].transform("size") - 1
    return p


def add_shares(p: pd.DataFrame) -> pd.DataFrame:
    mkt = ["county_fips_pr", "month"]
    p["share"] = p["members"] / p["adult_pop"]
    p["inside_share"] = p.groupby(mkt)["share"].transform("sum")
    p["s0"] = 1 - p["inside_share"]
    p["nest_share"] = p.groupby(mkt + ["nest"])["share"].transform("sum")
    p["within_nest_share"] = p["share"] / p["nest_share"]
    p["n_brands_in_nest"] = p.groupby(mkt + ["nest"])["brand"].transform("size")
    p["ln_s_jg"] = np.log(p["within_nest_share"])
    p["ln_n_clubs"] = np.log(p["n_clubs"])
    p["s0_le0"] = p["s0"] <= 0
    n_bad = p.loc[p["s0_le0"]].groupby(mkt).ngroups
    log(f"shares: market size = adult_pop; {n_bad} market-months with s0 <= 0 (y missing there); "
        f"inside share mean {p.inside_share.mean():.3f}, max {p.inside_share.max():.3f}")
    p["y"] = np.log(p["share"]) - np.log(p["s0"].where(~p["s0_le0"]))
    # Alternative market size = 2 x adults (shares halve; within-nest shares unchanged); s0 > 0 everywhere
    s0_2x = 1 - p["inside_share"] / 2
    assert (s0_2x > 0).all()
    p["s0_2x"] = s0_2x
    p["y_2x"] = np.log(p["share"] / 2) - np.log(s0_2x)
    return p


COLUMNS = [
    # keys
    "county_fips_pr", "county_name", "state", "month", "brand", "nest",
    # demand
    "visits", "members", "share", "s0", "inside_share", "nest_share", "within_nest_share", "ln_s_jg", "y",
    "s0_le0", "s0_2x", "y_2x",
    # price
    "price", "upper_price", "promo_price", "promo_days", "pf_post", "low_conf_price", "low_conf_share",
    # supply / instruments
    "n_clubs", "ln_n_clubs", "n_clubs_open_c", "n_rival_same_nest", "n_rival_other_nest",
    "n_rival_brands_same_nest", "n_brands_in_nest",
    # market
    "adult_pop", "median_income", "median_income_moe", "acs_year", "nyc_dma_share", "share_nyc_dma",
    "n_pf_clubs", "n_budget_clubs", "n_premium_clubs", "n_chain_clubs", "n_other_gyms", "n_all_gyms",
]


def summary(p: pd.DataFrame) -> str:
    by_brand = (p.groupby(["nest", "brand"])
                .agg(rows=("share", "size"), markets=("county_fips_pr", "nunique"),
                     mean_price=("price", "mean"), price_sd=("price", "std"),
                     members=("members", "sum"), mean_share=("share", "mean"))
                .reset_index().sort_values(["nest", "members"], ascending=[True, False]))
    mm = p.groupby(["county_fips_pr", "month"]).agg(inside=("inside_share", "first")).reset_index()
    top = (p.groupby(["county_fips_pr", "county_name"]).inside_share.mean()
           .sort_values(ascending=False).head(8).reset_index())
    lines = [
        "# Part D: estimation panel summary",
        "",
        "Built by `partD_model/src/d1_build_panel.py`. One row per market (`county_fips_pr`) x brand x month.",
        "",
        f"- **Rows:** {len(p):,}; **markets:** {p.county_fips_pr.nunique()}; **months:** {p.month.nunique()} "
        f"({min(p.month)} to {max(p.month)}); **market-months:** {len(mm):,}; **brands:** {p.brand.nunique()}",
        f"- **Market size:** adult population (ACS). Mean inside share {mm.inside.mean():.1%}, "
        f"median {mm.inside.median():.1%}, max {mm.inside.max():.1%}.",
        f"- **Brand alone in its nest** (within-nest share = 1): {(p.n_brands_in_nest == 1).mean():.1%} of rows.",
        f"- **Rows with any low-confidence price:** {p.low_conf_price.mean():.1%}.",
        "",
        "## By brand",
        "",
        "| Nest | Brand | Rows | Markets | Mean price | Price SD | Mean share of adults |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in by_brand.itertuples():
        lines.append(f"| {r.nest} | {r.brand} | {r.rows:,} | {r.markets} | ${r.mean_price:,.2f} | "
                     f"{r.price_sd:.2f} | {r.mean_share:.2%} |")
    lines += ["", "## Markets with the highest inside share (mean over months)", "",
              "| Market | Name | Inside share |", "|---|---|---|"]
    for r in top.itertuples():
        lines.append(f"| {r.county_fips_pr} | {r.county_name} | {r.inside_share:.1%} |")
    n_bad = p.loc[p["s0_le0"]].groupby(["county_fips_pr", "month"]).ngroups
    lines += ["", f"Inside shares above ~30% are more than plausible gym membership. Big suburban clubs get 2-4x the "
              f"Advan visits of the median club the visits-to-members factors are calibrated on, and some sit in "
              f"malls. {n_bad} market-months have s0 <= 0 (`y` missing there); `y_2x` uses market size = 2 x adults "
              f"and is defined everywhere. See `partD_model/HANDOFF_D.md`.", ""]
    return "\n".join(lines)


def main() -> None:
    data = load()
    c = club_month(data)
    g = aggregate(c)
    p = add_markets(g, data)
    p = add_shares(p)
    p = p[COLUMNS].sort_values(["county_fips_pr", "brand", "month"]).reset_index(drop=True)

    # Members are conserved from club to panel
    assert np.isclose(p["members"].sum(), c["members"].sum())
    assert not p.duplicated(["county_fips_pr", "brand", "month"]).any()

    p.to_parquet(CLEAN / "estimation_panel.parquet", index=False)
    log(f"wrote data/clean/estimation_panel.parquet: {len(p):,} rows x {p.shape[1]} columns")

    OUT.mkdir(exist_ok=True)
    (OUT / "d1_panel_summary.md").write_text(summary(p), encoding="utf-8")
    (OUT / "d1_build_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
