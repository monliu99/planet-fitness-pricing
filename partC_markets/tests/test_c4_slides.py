"""Tests for c4_slides: the deck builds on Coley's template and slide 6 shows c3's numbers."""
import sys
from pathlib import Path

import pytest
from pptx import Presentation

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partC_markets" / "src"))

import c4_slides as c4  # noqa: E402

pytestmark = pytest.mark.skipif(not (c4.TABLE.exists() and c4.CHART.exists()), reason="run c3_heterogeneity.py first")


def slide_text(slide) -> str:
    return "\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)


def test_builds_on_coley_theme_with_c3_numbers(tmp_path):
    t = c4.results()
    prs = Presentation(str(c4.TEMPLATE))
    assert len(prs.slides) == 0 and any(lay.name == "B_CONTENT" for lay in prs.slide_layouts)
    c4.slide_6(prs, t)
    c4.slide_6_backup(prs, t)
    c4.slide_9(prs)
    prs.save(str(tmp_path / "deck.pptx"))
    s6, backup, s9 = Presentation(str(tmp_path / "deck.pptx")).slides
    gap = c4.row(t, c4.c3.CHART_SPEC)
    assert c4.pts(gap["pct"]) in slide_text(s6) and f"p = {gap['p']:.2f}" in slide_text(s6)
    table = next(s for s in backup.shapes if s.has_table).table
    assert table.cell(1, 3).text.startswith(c4.pts(gap["pct"]))
    assert len(table.rows) == 8
    assert all(sl.has_notes_slide and sl.notes_slide.notes_text_frame.text for sl in (s6, backup, s9))
