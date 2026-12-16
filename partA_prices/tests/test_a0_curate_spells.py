"""Tests for a0_curate_spells: every spell traces to a sourced research row; nothing is dropped."""
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partA_prices" / "src"))

import a0_curate_spells as a0  # noqa: E402


def research():
    return {"g": pd.DataFrame({
        "brand": ["Crunch", "Crunch", "Blink"], "tier": ["Base", "Base", "Blue"], "base_price": ["9.99", "12.99", "15"],
        "location": ["Norwalk, CT", "Union Square, NY", "Bronx, NY"],
        "source_url": ["http://a", "http://b", "http://c"], "evidence_quote": ["$9.99", "$12.99", "$15"],
        "valid_from": ["2023-01-01", "2024-01-01", "2023-05-01"], "valid_to": ["", "", ""],
        "confidence": ["high"] * 3, "note": ["n1", "n2", "n3"],
    })}


def spec(**over):
    row = {"group": "g", "row": "0", "state": "CT", "series": "base", "valid_from": "2023-01-01",
           "valid_to": "2026-10-31", "confidence": "high", "note": "Norwalk"}
    return pd.DataFrame([{**row, **over}])


def test_spell_copies_source_and_unused_rows_become_reference():
    out = a0.curate(spec(), research())
    base = out[out.series == "base"].iloc[0]
    assert base.source_url == "http://a" and base.evidence_quote == "$9.99" and base.state == "CT"
    refs = out[out.series == "reference"]
    assert len(refs) == 2 and set(refs.state) == {"NY"}


def test_out_of_range_row_raises():
    with pytest.raises(ValueError, match="out of range"):
        a0.curate(spec(row="9"), research())


def test_unsourced_row_raises():
    r = research()
    r["g"].loc[0, "evidence_quote"] = ""
    with pytest.raises(ValueError, match="no source"):
        a0.curate(spec(), r)


def test_real_spec_curates_cleanly():
    out = a0.curate(pd.read_csv(a0.SPEC, dtype=str).fillna(""), a0.load_research())
    spells = out[out.series != "reference"]
    assert spells.source_url.str.startswith("http").all()
    assert (spells.evidence_quote.str.strip() != "").all()
    n_research = sum(len(r) for r in a0.load_research().values())
    assert len(out[out.series == "reference"]) + spells.drop_duplicates(["research_file", "research_row"]).shape[0] == n_research
