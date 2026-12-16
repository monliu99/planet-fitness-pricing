"""Role A: turn raw price research into dated price spells.

Inputs
- partA_prices/aux/research/<group>.csv: raw observations from the price research (one row per price seen at a
  club or chain on a date, each with source_url and an exact evidence_quote).
- partA_prices/aux/price_spells_spec.csv: the curation decisions. Each row picks one research row (group, 0-based
  row) and gives it a state (CT, NY, both), an optional region (e.g. ny_dma, see aux/regions.csv), a series
  (base, upper, promo) and the dates it applies; optional source_override replaces a blocked live URL with an
  archived copy of the same page.

Curation rules (applied by hand in the spec, checked by a1's tests)
- Base tier = the lowest standard monthly plan for a new member at a representative CT/NY club, before promotions
  and excluding enrollment/annual fees. Exceptions are explained in the spec note (e.g. Equinox All Access).
- A price runs from its first sighting until the day before the next price's first sighting. The first observed
  price is carried back to Jan 2023 and the last carried forward to Oct 2026; carried spans are marked low confidence
  when they extend more than a few months beyond any observation.
- If a state has no observation, the other state's price is used and the note says so.

Outputs: partA_prices/aux/price_events.csv (spells + every unused research row as series=reference) and
data/clean/pf_black_card_share.csv (PF Black Card share of members, from the "Black Card share" research rows).
Run from the repo root: python partA_prices/src/a0_curate_spells.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
AUX = ROOT / "partA_prices" / "aux"
SPEC = AUX / "price_spells_spec.csv"
RESEARCH = AUX / "research"
OUT = AUX / "price_events.csv"
SHARE_OUT = ROOT / "data" / "clean" / "pf_black_card_share.csv"

KEEP = ["brand", "tier", "base_price", "annual_fee", "enrollment_fee", "location", "source_url", "source_date",
        "accessed", "evidence_quote"]
COLS = ["brand", "state", "region", "series", "tier", "base_price", "annual_fee", "enrollment_fee", "valid_from", "valid_to",
        "location", "confidence", "note", "source_url", "source_date", "evidence_quote", "research_file",
        "research_row", "research_note"]


def _state_of(location: str) -> str:
    loc = f" {location} "
    ct, ny = " CT" in loc or "Connecticut" in loc, " NY" in loc or "New York" in loc
    return "CT" if ct and not ny else "NY" if ny and not ct else "both"


def load_research() -> dict[str, pd.DataFrame]:
    return {p.stem: pd.read_csv(p, dtype=str).fillna("") for p in sorted(RESEARCH.glob("*.csv"))}


def curate(spec: pd.DataFrame, research: dict[str, pd.DataFrame]) -> pd.DataFrame:
    spells, used = [], set()
    for s in spec.itertuples(index=False):
        if s.group not in research:
            raise ValueError(f"spec refers to missing research file {s.group}.csv")
        r = research[s.group]
        if not 0 <= int(s.row) < len(r):
            raise ValueError(f"spec row {s.group}:{s.row} out of range")
        obs = r.iloc[int(s.row)]
        if not obs["source_url"].startswith("http") or not obs["evidence_quote"].strip():
            raise ValueError(f"{s.group}:{s.row} has no source URL or quote")
        used.add((s.group, int(s.row)))
        override = getattr(s, "source_override", "")
        spells.append({**{k: obs.get(k, "") for k in KEEP}, "state": s.state,
                       "region": getattr(s, "region", ""), "series": s.series,
                       "valid_from": s.valid_from, "valid_to": s.valid_to, "confidence": s.confidence,
                       "note": s.note, "research_file": s.group, "research_row": int(s.row),
                       "research_note": obs.get("note", "")})
        if override:
            spells[-1]["source_url"] = override
    refs = []
    for group, r in research.items():
        for i, obs in r.iterrows():
            if (group, i) in used:
                continue
            refs.append({**{k: obs.get(k, "") for k in KEEP}, "state": _state_of(obs["location"]), "region": "",
                         "series": "reference", "valid_from": obs["valid_from"], "valid_to": obs["valid_to"],
                         "confidence": obs["confidence"], "note": "", "research_file": group, "research_row": i,
                         "research_note": obs.get("note", "")})
    out = pd.DataFrame(spells + refs)[COLS]
    order = {"base": 0, "upper": 1, "promo": 2, "reference": 3}
    return out.sort_values(["brand", "series", "state", "valid_from"], key=lambda c: c.map(order) if c.name == "series" else c,
                           kind="stable").reset_index(drop=True)


def black_card_share(research: dict[str, pd.DataFrame]) -> pd.DataFrame:
    r = pd.concat(research.values(), ignore_index=True)
    s = r[(r["brand"] == "Planet Fitness") & r["tier"].str.startswith("Black Card share")].copy()
    s["black_card_share"] = s["note"].str.extract(r"share=([0-9.]+)")[0].astype(float)
    s = s.rename(columns={"valid_from": "period_end"}).sort_values("period_end")
    return s[["period_end", "black_card_share", "source_url", "evidence_quote", "note"]]


def main() -> None:
    spec = pd.read_csv(SPEC, dtype=str).fillna("")
    research = load_research()
    out = curate(spec, research)
    out.to_csv(OUT, index=False)
    black_card_share(research).to_csv(SHARE_OUT, index=False)
    n = out.series.value_counts().to_dict()
    print(f"wrote {OUT.relative_to(ROOT)}: {n}")


if __name__ == "__main__":
    main()
