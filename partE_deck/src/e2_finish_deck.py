"""Finish the team deck (Role E): title slide, takeaways slide, slide 4 footnote, slide 10 row E.

Reads partE_deck/_out/merged_raw.pptx (from e1_merge_deck.py), writes partE_deck/_out/final_deck.pptx.
New shapes are copies of Coley's own shapes (tags, cards, badges, text styles), so they match the deck.
Run from the repo root: python partE_deck/src/e2_finish_deck.py
"""

import re
import copy
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "partE_deck/_out/merged_raw.pptx"
OUT = ROOT / "partE_deck/_out/final_deck.pptx"

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
q = lambda tag: "{%s}%s" % (A_NS, tag)

# ---- text -------------------------------------------------------------------------------------------------

TEAM = "Mo Liu  ·  Coley Smith  ·  Izzy Goldstein  ·  Holly Briffa  ·  Elena Schiefele"
COURSE = "MGT 634 Empirical Strategy with AI  ·  Yale SOM  ·  December 15, 2026"

QUESTIONS = [  # (question, which part answers it)
    ("Did PF's foot traffic fall relative to nearby rival gyms?", "Part B · slides 4–5"),
    ("Was the drop bigger in poorer or more crowded markets?", "Part C · slide 6"),
    ("How price-sensitive is gym demand, and where do lost members go?", "Part D · slides 7–9"),
]

STATS = [  # (number, label)
    ("< 5%", "Largest drop in PF visits the data allow (slide 5)"),
    ("≤ 1.6%", "of members PF could lose from $10 → $15 (slide 9)"),
    ("18%", "of PF's lost members go to budget rivals (slide 9)"),
    ("−7.3 pts", "PF in NYC's 4 boroughs vs. suburbs (slide 6)"),
]

TAKEAWAYS = [  # (bold lead, rest)
    ("Pricing power: ", "about 50% more revenue per new member, with no visible loss of traffic."),
    ("Grandfathering made it safe: ", "existing members kept $10, so only new joiners paid $15."),
    ("Watch crowded city markets: ", "the only dip was where Blink and Crunch, PF's closest rivals, are a short trip away."),
]

# Speaker notes written before Holly's extra model slide moved her results from slide 8 to slide 9
NOTE_FIXES = {
    "PART C · MARKETS": ("Holly's result on slide 8", "Holly's result on slide 9"),
    "AI & LIMITATIONS": ("which is why slide 8 shows", "which is why slide 9 shows"),
}

NEXT_STEPS = [
    ("Profit: ", "which price maximizes PF's profit, not just its members?"),
    ("Prices: ", "club-level price histories and PF's 2023 test stores ($12.99 and $15)."),
    ("Scope: ", "Black Card, joining fees and promotions; a longer timeframe."),
    ("Geography: ", "non-Northeast and rural markets, where PF's rivals differ."),
]

FOOTNOTE = ("* Dropping 62 duplicate Advan listings (701 gyms, 204 PF, as on slide 3) gives the same result: "
            "NYC metro +0.1% instead of −0.2%, all PF +3.7% instead of +3.8%.")
FOOTNOTE_NOTE = ("Footnote: Holly found 62 clubs that Advan lists twice. Slide 3 counts gyms without them (701); "
                 "this slide keeps all 760 listings, as in Coley's main run. Without the duplicates every estimate "
                 "moves by about 1 point or less (partB_visits/_out/dedup/README.md).")

ROW_E = "Claude Code merged the five slide files and checked numbers across slides"

TITLE_NOTES = (
    "In June 2024 Planet Fitness raised its Classic membership from $10 to $15 for new members, its first price "
    "increase since 1998, and it had already tested $14.99 in the New York area six months earlier. We use those "
    "two price changes to ask how price-sensitive demand for budget gyms is. Three questions, each answered by one "
    "part of the team: did PF's foot traffic fall relative to nearby rival gyms; was the drop bigger in poorer or "
    "more crowded markets; and, from a demand model, how price-sensitive is gym demand and where do lost members "
    "go? We study Connecticut and New York, using phone-location visits to about 700 gyms from 2023 to 2026.")

TAKEAWAY_NOTES = (
    "Three things for a manager. First, Planet Fitness had pricing power: a 50% higher price for new members "
    "brought in about 50% more revenue per new member with no visible loss of foot traffic. The event study rules "
    "out a drop bigger than about 5%, and the demand model caps the loss at about 1.6% of members. Second, "
    "grandfathering is part of why it worked: existing members kept $10, so the increase only reached new joiners. "
    "Third, the place to watch is dense city markets. The only dip we found was in New York City's four big "
    "boroughs, where Blink and Crunch are a short trip away, and the demand model also picks Crunch and Blink as "
    "PF's closest rivals. That result rests on four counties, so it is a signal, not proof. "
    "Most members who leave PF don't switch to another chain at all. Next steps: use the demand model to find the "
    "profit-maximizing price; collect club-level price histories, including PF's 2023 test stores; add the "
    "Black Card, fees, promotions and a longer window; and look at rural markets and markets outside the "
    "Northeast, where PF's rivals differ.")


# ---- shape helpers ----------------------------------------------------------------------------------------

def find(slide, name=None, startswith=None):
    for sh in slide.shapes:
        if name is not None and sh.name == name:
            return sh
        if startswith is not None and sh.has_text_frame and sh.text_frame.text.startswith(startswith):
            return sh
    raise KeyError(name or startswith)


def next_id(slide):
    return max(int(e.get("id")) for e in slide.shapes._spTree.iter("{%s}cNvPr" % P_NS)) + 1


def clone(src_shape, slide, name, x, y, w, h):
    el = copy.deepcopy(src_shape._element)
    cnv = el.find(".//{%s}cNvPr" % P_NS)
    cnv.set("id", str(next_id(slide)))
    cnv.set("name", name)
    slide.shapes._spTree.append(el)
    off, ext = el.find(".//" + q("off")), el.find(".//" + q("ext"))
    off.set("x", str(Inches(x))); off.set("y", str(Inches(y)))
    ext.set("cx", str(Inches(w))); ext.set("cy", str(Inches(h)))
    return el


def run(text, sz=14, bold=False, color="tx1", italic=False):
    r = etree.Element(q("r"))
    rpr = etree.SubElement(r, q("rPr"), lang="en-US", sz=str(sz * 100), b="1" if bold else "0",
                           i="1" if italic else "0", dirty="0")
    fill = etree.SubElement(rpr, q("solidFill"))
    etree.SubElement(fill, q("schemeClr"), val=color)
    etree.SubElement(r, q("t")).text = text
    return r


def set_paragraphs(el, paragraphs, algn="l", space_after=0):
    """Replace a cloned text box's paragraphs. paragraphs: list of lists of run elements."""
    body = el.find(".//{%s}txBody" % P_NS)
    for p in body.findall(q("p")):
        body.remove(p)
    for runs in paragraphs:
        p = etree.SubElement(body, q("p"))
        ppr = etree.SubElement(p, q("pPr"), algn=algn, indent="0", marL="0")
        if space_after:
            sa = etree.SubElement(ppr, q("spcAft"))
            etree.SubElement(sa, q("spcPts"), val=str(space_after * 100))
        etree.SubElement(ppr, q("buNone"))
        for r in runs:
            p.append(r)


def tag(slide, proto_box, proto_text, text, x, y, w, h=0.30):
    clone(proto_box, slide, f"{text} tag", x, y, w, h)
    t = clone(proto_text, slide, f"{text} tag text", x, y, w, h)
    set_paragraphs(t, [[run(text, sz=12, bold=True, color="bg1")]], algn="ctr")
    t.find(".//" + q("rPr")).set("spc", "100")


def badge(slide, proto_dot, proto_num, label, x, y):
    clone(proto_dot, slide, f"Badge {label}", x, y, 0.36, 0.36)
    n = clone(proto_num, slide, f"Badge {label} text", x, y, 0.36, 0.36)
    set_paragraphs(n, [[run(label, bold=True, color="bg1")]], algn="ctr")


def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ---- build ------------------------------------------------------------------------------------------------

def main() -> None:
    prs = Presentation(RAW)
    s = list(prs.slides)
    a_data, b_q, b_a, c_ai = s[1], s[2], s[3], s[8]
    title_only = next(l for l in prs.slide_layouts if l.name == "Title Only")

    # Prototypes (Coley's slides 4-5, Mo's restyled slide 3)
    P = {
        "tag": find(b_a, "Section tag"), "tag_text": find(b_a, "Section tag text"),
        "small_tag": find(b_a, "CONCLUSION tag"), "small_tag_text": find(b_a, "CONCLUSION tag text"),
        "card": find(b_a, "−0.2% card"), "card_num": find(b_a, "−0.2% number"), "card_lbl": find(b_a, "−0.2% label"),
        "outline_card": find(b_a, "Conclusion card"), "text": find(b_a, "Conclusion text"),
        "dot": find(b_q, "Step 1 badge"), "dot_num": find(b_q, "Step 1 number"),
        "source": find(a_data, startswith="Source:"),
    }

    # -- Slide 1: title ---------------------------------------------------------------------------------
    t = prs.slides.add_slide(title_only)
    tag(t, P["tag"], P["tag_text"], "MGT 634 · FINAL PROJECT", 0.5, 0.30, 2.75, 0.32)
    title = next(iter(t.placeholders))
    title.left, title.top, title.width, title.height = Inches(0.5), Inches(1.05), Inches(12.33), Inches(1.55)
    title.text_frame.text = "Planet Fitness raised its price by 50%. Did members walk away?"
    title.text_frame.paragraphs[0].runs[0].font.size = Pt(40)
    sub = clone(P["text"], t, "Subtitle", 0.5, 2.7, 12.33, 0.5)
    set_paragraphs(sub, [[run("How price-sensitive is demand for budget gyms? Evidence from Connecticut and New York, "
                              "2023–2026", sz=20, color="tx2")]])
    for i, (question, part) in enumerate(QUESTIONS):
        x = 0.5 + i * (3.94 + 0.255)
        clone(P["card"], t, f"Question {i + 1} card", x, 3.5, 3.94, 1.6)
        badge(t, P["dot"], P["dot_num"], str(i + 1), x + 0.25, 3.75)
        qt = clone(P["text"], t, f"Question {i + 1} text", x + 0.75, 3.72, 2.95, 1.25)
        set_paragraphs(qt, [[run(question, sz=16, bold=True)], [run(part, sz=14, color="accent1")]], space_after=6)
    team = clone(P["text"], t, "Team", 0.5, 5.6, 12.33, 0.4)
    set_paragraphs(team, [[run(TEAM, sz=16, bold=True)]])
    course = clone(P["text"], t, "Course and date", 0.5, 6.05, 12.33, 0.35)
    set_paragraphs(course, [[run(COURSE, sz=14, color="tx2")]])
    set_notes(t, TITLE_NOTES)

    # -- Slide 11: takeaways ------------------------------------------------------------------------------
    k = prs.slides.add_slide(title_only)
    tag(k, P["tag"], P["tag_text"], "TAKEAWAYS", 0.5, 0.30, 1.45, 0.32)
    next(iter(k.placeholders)).text_frame.text = "A 50% price rise cost PF few members, and few went to rivals"
    w, gap = 2.9, (12.33 - 4 * 2.9) / 3
    for i, (num, label) in enumerate(STATS):
        x = 0.5 + i * (w + gap)
        clone(P["card"], k, f"Stat {i + 1} card", x, 1.62, w, 1.45)
        n = clone(P["card_num"], k, f"Stat {i + 1} number", x + 0.18, 1.72, w - 0.36, 0.6)
        set_paragraphs(n, [[run(num, sz=34, bold=True, color="accent1")]])
        lb = clone(P["card_lbl"], k, f"Stat {i + 1} label", x + 0.18, 2.36, w - 0.36, 0.65)
        set_paragraphs(lb, [[run(label)]])
    tag(k, P["small_tag"], P["small_tag_text"], "FOR A MANAGER", 0.5, 3.35, 1.6)
    for i, (lead, rest) in enumerate(TAKEAWAYS):
        y = 3.8 + i * 0.88
        badge(k, P["dot"], P["dot_num"], str(i + 1), 0.5, y)
        tx = clone(P["text"], k, f"Takeaway {i + 1}", 1.0, y - 0.02, 7.2, 0.8)
        set_paragraphs(tx, [[run(lead, bold=True, color="accent1"), run(rest)]])
    clone(P["outline_card"], k, "Next steps card", 8.45, 3.35, 4.38, 3.0)
    tag(k, P["small_tag"], P["small_tag_text"], "NEXT STEPS", 8.65, 3.55, 1.3)
    ns = clone(P["text"], k, "Next steps text", 8.65, 4.0, 3.98, 2.25)
    set_paragraphs(ns, [[run(lead, bold=True, color="accent1"), run(rest)] for lead, rest in NEXT_STEPS],
                   space_after=6)
    src = clone(P["source"], k, "Source", 0.5, 6.95, 12.33, 0.35)
    set_paragraphs(src, [[run("Source: team estimates on slides 4–9 (Advan foot traffic via Dewey, chain prices, "
                              "SEC filings, ACS).", sz=11, color="tx2")]])
    set_notes(k, TAKEAWAY_NOTES)

    # -- Slide 4: footnote on the gym count ---------------------------------------------------------------
    step1 = find(b_q, "Step 1 text")
    for r in step1.text_frame.paragraphs[1].runs:
        if "760 CT + NY gyms" in r.text:
            r.text = r.text.replace("760 CT + NY gyms", "760 CT + NY gyms*")
    # The layout's source line has no room for a footnote, so this slide gets the "Title Only" layout and its
    # own bottom text: the footnote, then the layout's source line word for word.
    layout_rel = next(r for r in b_q.part.rels.values() if r.reltype == RT.SLIDE_LAYOUT)
    source_text = next(sh.text_frame.text for sh in b_q.slide_layout.shapes
                       if sh.has_text_frame and sh.text_frame.text.startswith("Source:"))
    layout_rel._target = title_only.part
    fn = clone(P["source"], b_q, "Source and footnote", 0.5, 6.87, 12.33, 0.55)
    set_paragraphs(fn, [[run(FOOTNOTE, sz=10, color="tx2")], [run(source_text, sz=10, color="tx2")]])
    notes = b_q.notes_slide.notes_text_frame
    notes.text = notes.text + "\n\n" + FOOTNOTE_NOTE

    # -- Slide 10: Elena's AI line ------------------------------------------------------------------------
    row_e = find(c_ai, "AI row E")
    runs = row_e.text_frame.paragraphs[0].runs
    runs[1].text = ROW_E
    rpr = runs[1]._r.find(q("rPr"))
    rpr.set("i", "0")
    rpr.find(".//" + q("schemeClr")).set("val", "tx1")
    row_e.height = Inches(0.52)
    # Issue #24: the A-E badges already tie each row to a part, so drop the names ("Prices (Mo): " -> "Prices: ").
    for letter in "ABCDE":
        lead = find(c_ai, f"AI row {letter}").text_frame.paragraphs[0].runs[0]
        lead.text = re.sub(r" \([^)]*\)", "", lead.text)

    # -- Speaker notes that still use the old slide numbers ---------------------------------------------------
    for slide in s:
        first = slide.shapes[0].text_frame.text if slide.shapes[0].has_text_frame else ""
        tags = [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.name.endswith("text")]
        for key, (old, new) in NOTE_FIXES.items():
            if key in tags + [first]:
                tf = slide.notes_slide.notes_text_frame
                assert old in tf.text, f"note fix not found: {old}"
                for p in tf.paragraphs:
                    for r in p.runs:
                        r.text = r.text.replace(old, new)

    # -- One look across parts (formatting only, no wording changes) ------------------------------------------
    # Izzy's slides and the two new ones keep PowerPoint's default text inset on the title, so their titles sit
    # 0.1" right of the tag; Coley's and Holly's titles have no inset. Izzy's tags also lack the letter spacing.
    for slide in prs.slides:
        body_pr = next(iter(slide.placeholders))._element.find(".//" + q("bodyPr"))
        if body_pr.get("lIns") is None:
            body_pr.set("lIns", "0"); body_pr.set("rIns", "0")
        for sh in slide.shapes:
            if sh.has_text_frame and sh.name.endswith("tag text"):
                for r in sh._element.iter(q("rPr")):
                    r.set("spc", r.get("spc", "100"))

    # -- Order: title, team slides 2-10, takeaways, backup ------------------------------------------------
    lst = prs.slides._sldIdLst
    ids = list(lst)
    title_id, take_id = ids[-2], ids[-1]
    body, backup = ids[:9], ids[9:10]
    for e in ids:
        lst.remove(e)
    for e in [title_id, *body, take_id, *backup]:
        lst.append(e)

    prs.save(OUT)
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(prs.slides)} slides (11 + 1 backup)")


if __name__ == "__main__":
    main()
