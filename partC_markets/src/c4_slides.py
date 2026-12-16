"""Part C, step 4: slides 6 (+ backup table) and 9 in the team deck's style (Coley's B_slides_4_5.pptx).

The slides sit on an empty copy of Coley's deck (his theme colors, Calibri, and his "B_CONTENT" layout; none of
his slides), so every color is a theme color and follows the deck's theme when Elena merges the slides. Numbers on
slide 6 and the backup come from c3's table, so rerun c3 first. Slide 9 text is the team's lines (Mo's AI log,
Holly's D_slides_7_8_draft.md, Coley's handoff); Elena's line is still a placeholder. Coley's layout prints the
deck's source line at the bottom (Advan, prices, NYC-area definition), so content stops at 6.85 in.

Run from the repo root:
    uv run --project partC_markets partC_markets/src/c3_heterogeneity.py
    uv run --project partC_markets partC_markets/src/c4_slides.py
    # once, to rebuild the empty template from Coley's deck:
    uv run --project partC_markets partC_markets/src/c4_slides.py --template-from path/to/B_slides_4_5.pptx
Output: partC_markets/_out/C_slides_6_9.pptx
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "partC_markets" / "src"))
import c3_heterogeneity as c3  # noqa: E402

TEMPLATE = ROOT / "partC_markets" / "aux" / "coley_style_template.pptx"
OUT = ROOT / "partC_markets" / "_out"
CHART = OUT / "c3_heterogeneity.png"
TABLE = OUT / "c3_heterogeneity_table.csv"

T = MSO_THEME_COLOR
PURPLE, LAVENDER, WHITE, INK = T.ACCENT_1, T.BACKGROUND_2, T.BACKGROUND_1, T.TEXT_1
GOLD, RED, YELLOW, GRAY = T.ACCENT_2, T.ACCENT_3, T.ACCENT_6, T.TEXT_2   # Coley's theme slots


# ---------------------------------------------------------------- template and shape helpers (Coley's geometry)
def make_template(src: Path) -> None:
    """Coley's deck minus his slides: keeps the theme, master and B_CONTENT layout."""
    prs = Presentation(str(src))
    ids = prs.slides._sldIdLst
    for sld in list(ids):
        prs.part.drop_rel(sld.rId)
        ids.remove(sld)
    prs.core_properties.title = "Planet Fitness pricing"
    prs.save(str(TEMPLATE))
    print(f"Wrote {TEMPLATE.relative_to(ROOT)} from {src}")


def no_shadow(shape) -> None:
    shape.shadow.inherit = False


def box(slide, x, y, w, h, fill, line=None, line_w=1.0, radius=0.12, name="Card", shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.fill.solid()
    s.fill.fore_color.theme_color = fill
    s.line.fill.solid()
    s.line.fill.fore_color.theme_color = line or fill
    s.line.width = Pt(line_w)
    no_shadow(s)
    return s


def text(slide, x, y, w, h, paragraphs, size=14, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, name="Text",
         space_after=0):
    """paragraphs: list of paragraphs; each a string or a list of (text, {bold, color, italic, size}) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if space_after and i < len(paragraphs) - 1:
            p.space_after = Pt(space_after)
        runs = [(para, {})] if isinstance(para, str) else para
        for txt, fmt in runs:
            r = p.add_run()
            r.text = txt
            f = r.font
            f.size = Pt(fmt.get("size", size))
            f.bold = fmt.get("bold", False)
            f.italic = fmt.get("italic", False)
            f.color.theme_color = fmt.get("color", INK)
    return tb


def tag(slide, x, y, w, label, h=0.30):
    box(slide, x, y, w, h, PURPLE, radius=0.5, name=f"{label} tag")
    text(slide, x, y, w, h, [[(label, {"bold": True, "color": WHITE, "size": 12})]], anchor=MSO_ANCHOR.MIDDLE,
         align=PP_ALIGN.CENTER, name=f"{label} tag text")


def badge(slide, x, y, label, d=0.36):
    box(slide, x, y, d, d, PURPLE, name=f"Badge {label}", shape=MSO_SHAPE.OVAL)
    text(slide, x, y, d, d, [[(label, {"bold": True, "color": WHITE})]], anchor=MSO_ANCHOR.MIDDLE,
         align=PP_ALIGN.CENTER, name=f"Badge {label} text")


def new_slide(prs, section: str, title: str, notes: str):
    layout = next(lay for lay in prs.slide_layouts if lay.name == "B_CONTENT")
    slide = prs.slides.add_slide(layout)
    title_ph = next(ph for ph in slide.placeholders if ph.placeholder_format.type == 1)  # TITLE (idx 100 here)
    title_ph.text_frame.text = title
    tag(slide, 0.5, 0.30, 0.16 + 0.105 * len(section), section, h=0.32)
    slide.notes_slide.notes_text_frame.text = notes
    return slide


# ---------------------------------------------------------------- numbers from c3
def pts(x: float) -> str:
    return c3.signed(x).replace("%", "\u00a0pts")   # no-break space keeps "pts" with its number


def results() -> pd.DataFrame:
    return pd.read_csv(TABLE).set_index(["spec", "dimension", "region", "group"])


def row(t, spec, dim="competition", reg="dma", grp="high - low"):
    return t.loc[(spec, dim, reg, grp)]


def all_gyms_groups() -> tuple[list[str], list[str]]:
    """NYC-area markets in the 'more' / 'fewer' groups when every gym counts (backup footnote)."""
    g, _ = c3.add_groups(c3.load(), c3.DIMENSIONS["all_gyms"]["col"])
    pf = g[(g["pf"] == 1) & (g["region"] == "dma")].drop_duplicates("club_id")
    names = pd.read_parquet(ROOT / "data" / "clean" / "market_county_month.parquet",
                            columns=["county_fips_pr", "county_name"]).drop_duplicates().set_index("county_fips_pr")
    short = {"Bronx County": "the Bronx", "Kings County": "Brooklyn", "New York County": "Manhattan",
             "Queens County": "Queens", "Western Connecticut Planning Region": "western CT"}

    def label(fips):
        n = names.loc[fips, "county_name"]
        return short.get(n, n.replace(" County", "").replace(" Planning Region", ""))
    order = lambda n: n.removeprefix("the ")  # noqa: E731  (sort "the Bronx" under B)
    more = sorted({label(f) for f in pf.loc[pf["high"], "county_fips_pr"]}, key=order)
    fewer = sorted({label(f) for f in pf.loc[~pf["high"], "county_fips_pr"]}, key=order)
    return more, fewer


# ---------------------------------------------------------------- slide 6
def slide_6(prs, t) -> None:
    main = c3.CHART_SPEC
    gap, hi, lo = (row(t, main), row(t, main, grp="high"), row(t, main, grp="low"))
    fe = row(t, "group x month FE")
    dup = row(t, "without duplicate clubs")
    blink = row(t, "control without Blink")
    inc_p = t.xs("income", level="dimension").xs("high - low", level="group")["p"].min()
    notes = (
        "Coley showed the price rise didn't cost PF traffic overall. We asked whether that held everywhere. We split "
        "PF's clubs at the median within each region, by the county's median household income and by the number of "
        "budget rival clubs (Blink, Crunch, Edge, Retro) in November 2023, before either price change, and ran "
        "slide 5's model for each group.\n\n"
        f"Income made no difference in either region (p of at least {inc_p:.2f} in every version). Competition "
        f"might: in NYC's four big boroughs, where 16 to 27 budget rival clubs compete in each county, PF's visits "
        f"slipped {abs(hi['pct']):.1f}% against competitors, while in the NYC suburbs they rose {lo['pct']:.1f}%: a "
        f"{abs(gap['pct']):.1f}-point gap. At $14.99, PF's edge over Blink and Crunch shrank from about $12 to $7 a "
        "month, and those gyms are a short trip away. It fits Holly's result on slide 8: the few leavers who switch "
        "go mostly to Crunch and Blink.\n\n"
        f"Two cautions. It rests on 4 markets. And when PF is compared only with gyms in the same kind of market, "
        f"the gap shrinks to {abs(fe['pct']):.1f} points (p = {fe['p']:.2f}), so part of it may be a borough-wide "
        "trend. Outside the NYC area PF was already out-growing competitors before its price change, so compare "
        "its two groups with each other, not with zero.")
    s = new_slide(prs, "PART C · MARKETS", "Did the price rise hit harder in poorer or more crowded markets?", notes)

    box(s, 0.5, 1.62, 12.33, 0.82, LAVENDER, name="Hypothesis card")
    tag(s, 0.70, 1.88, 1.30, "HYPOTHESIS")
    text(s, 2.25, 1.62, 10.38, 0.82, [[
        ("If price-sensitive members left, PF should have lost the most ground ", {"size": 17}),
        ("where incomes are lower or cheap rivals are close by", {"size": 17, "bold": True}),
        (".", {"size": 17})]], anchor=MSO_ANCHOR.MIDDLE, name="Hypothesis text")

    tag(s, 0.5, 2.68, 1.10, "FINDING")
    text(s, 1.74, 2.66, 6.0, 0.34, [[("No income gap; PF slipped only where budget rivals are densest",
                                     {"size": 15, "bold": True})]], anchor=MSO_ANCHOR.MIDDLE, name="Finding headline")
    text(s, 0.5, 3.06, 7.3, 0.25, [[(
        "Same model as slide 5, by market group (median split within each region, Nov 2023)",
        {"size": 11, "color": GRAY})]], name="Method line")
    s.shapes.add_picture(str(CHART), Inches(0.5), Inches(3.34), height=Inches(3.5)).name = "Heterogeneity chart"

    x, w = 8.05, 4.78
    cw = (w - 0.24) / 2
    for i, (num, color, label) in enumerate([
            (pts(gap["pct"]), PURPLE, f"PF in NYC's 4 big boroughs vs. its suburbs (p = {gap['p']:.2f})"),
            ("4", RED, "markets behind that gap: a signal, not proof")]):
        cx = x + i * (cw + 0.24)
        box(s, cx, 2.68, cw, 1.48, LAVENDER, name=f"Stat card {i + 1}")
        text(s, cx + 0.18, 2.78, cw - 0.36, 0.55, [[(num, {"size": 30, "bold": True, "color": color})]],
             anchor=MSO_ANCHOR.MIDDLE, name=f"Stat {i + 1} number")
        text(s, cx + 0.18, 3.36, cw - 0.36, 0.75, [label], name=f"Stat {i + 1} label")

    box(s, x, 4.30, w, 1.62, WHITE, line=PURPLE, line_w=1.5, name="Conclusion card")
    tag(s, x + 0.2, 4.45, 1.30, "CONCLUSION")
    text(s, x + 0.2, 4.86, w - 0.4, 1.0, [
        [("Income: not supported. ", {"bold": True, "color": PURPLE}),
         ("Lower- and higher-income markets moved alike.", {})],
        [("Competition: weak support. ", {"bold": True, "color": PURPLE}),
         ("PF lost ground only where Blink and Crunch are a short trip away.", {})]],
        space_after=4, name="Conclusion text")

    box(s, x, 6.04, w, 0.81, YELLOW, line=GOLD, name="Robustness note")
    text(s, x + 0.18, 6.04, w - 0.36, 0.81, [[
        ("Holds ", {"bold": True}),
        (f"without duplicate clubs ({pts(dup['pct'])}) or Blink ({pts(blink['pct'])}); weaker vs. gyms in similar "
         f"markets (p = {fe['p']:.2f})", {})]], anchor=MSO_ANCHOR.MIDDLE, name="Robustness note text")


# ---------------------------------------------------------------- backup table
def slide_6_backup(prs, t) -> None:
    more, fewer = all_gyms_groups()
    moved = [b for b in ("the Bronx", "Brooklyn", "Queens", "Manhattan") if b in fewer]   # boroughs that switch
    inc_p = t.xs("income", level="dimension").xs("high - low", level="group")["p"].min()
    checks = [
        ("Main (slide 6): SEs clustered by market", c3.CHART_SPEC, "competition", False),
        ("SEs clustered by club, as on slide 5", "baseline", "competition", False),
        ("Without the 62 duplicate clubs Holly found", "without duplicate clubs", "competition", False),
        ("Without Blink in the comparison", "control without Blink", "competition", False),
        ("NYC test window only (Jan–Jun 2024)", "NYC test window (Jan-Jun 2024)", "competition", False),
        ("PF vs. gyms in the same group each month", "group x month FE", "competition", True),
        ("Gyms of any kind instead of budget rivals*", c3.CHART_SPEC, "all_gyms", False),
    ]
    notes = ("Backup if asked how solid the borough result is. Every check compares PF with competitor gyms before "
             "and after the NYC-area price change, for PF clubs in the four boroughs versus the NYC suburbs. The gap "
             "holds when we cluster differently, drop the duplicate clubs Holly found, drop Blink, or keep only the "
             "first six months. It weakens when PF is compared only with gyms in the same kind of market, which "
             "is the honest caveat: part of the gap may be a borough-wide trend. Counting gyms of every kind "
             "instead of cheap rivals reshuffles the groups and the gap disappears, so if anything matters it's "
             "cheap rivals specifically.\n\nBuilt by partC_markets/src/c3_heterogeneity.py; full table in "
             "partC_markets/_out/c3_heterogeneity_table.csv.")
    s = new_slide(prs, "PART C · BACKUP", "The borough gap holds in most checks, but rests on 4 markets", notes)
    n_rows, cols = len(checks) + 1, [5.3, 1.9, 1.9, 2.25, 0.98]
    shape = s.shapes.add_table(n_rows, len(cols), Inches(0.5), Inches(1.62), Inches(sum(cols)), Inches(0.5 * n_rows))
    shape.name = "Robustness table"
    tbl = shape.table
    tbl.first_row, tbl.horz_banding = True, False
    for j, wd in enumerate(cols):
        tbl.columns[j].width = Inches(wd)
    head = ["Check (NYC area)", "More budget rivals: 4 boroughs", "Fewer: NYC suburbs", "Gap (95% range)", "p"]

    def fill(cell, value, color=INK, bold=False, bg=WHITE, align=PP_ALIGN.LEFT):
        cell.fill.solid()
        cell.fill.fore_color.theme_color = bg
        cell.margin_left = cell.margin_right = Inches(0.1)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = value
        r.font.size, r.font.bold = Pt(14), bold
        r.font.color.theme_color = color

    for j, h in enumerate(head):
        fill(tbl.cell(0, j), h, color=WHITE, bold=True, bg=PURPLE, align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
    for i, (label, spec, dim, weak) in enumerate(checks, start=1):
        g, h, lo = (row(t, spec, dim), row(t, spec, dim, grp="high"), row(t, spec, dim, grp="low"))
        bg = YELLOW if weak else (LAVENDER if i == 1 else WHITE)
        vals = [label, c3.signed(h["pct"]), c3.signed(lo["pct"]),
                f"{pts(g['pct'])} ({c3.signed(g['pct_lo']).replace('%', '')} to "
                f"{c3.signed(g['pct_hi']).replace('%', '')})",
                f"{g['p']:.2f}"]
        for j, v in enumerate(vals):
            fill(tbl.cell(i, j), v, bold=(i == 1), bg=bg, align=PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER)
        tbl.rows[i].height = Inches(0.46)
    tbl.rows[0].height = Inches(0.5)

    text(s, 0.5, 5.48, 12.33, 0.6, [[
        ("* Different groups: ", {"bold": True, "size": 12}),
        (f"counting every gym puts {', '.join(more[:-1])} and {more[-1]} in \"more\", and moves "
         f"{', '.join(moved[:-1])} and {moved[-1]} to \"fewer\". No gap there, so it's cheap rivals specifically "
         "that matter, if anything does.", {"size": 12})]],
        name="Footnote")
    box(s, 0.5, 6.12, 12.33, 0.72, LAVENDER, name="Income card")
    text(s, 0.7, 6.12, 11.93, 0.72, [[
        ("Income never mattered: ", {"bold": True, "color": PURPLE}),
        (f"the higher- minus lower-income gap has p ≥ {inc_p:.2f} in every check above, in both regions.", {})]],
        anchor=MSO_ANCHOR.MIDDLE, name="Income text")


# ---------------------------------------------------------------- slide 9
AI_ROWS = [  # (badge, part, line, lines it takes at 14 pt); confirm B with Coley, add E from Elena
    ("A", "Prices (Mo)", "Claude Code built the price file; an Antigravity reviewer checked every plan and change", 2),
    ("B", "Visits (Coley)", "an AI agent ran the Advan pull on Yale's cluster; the event study was checked "
                            "against pyfixest", 2),
    ("C", "Markets (Izzy)", "Claude Code built the county file and slide 6 on slide 5's code, so the numbers match",
     2),
    # Holly's wording (issue #16)
    ("D", "Model (Holly)", "Claude helped specify the nested logit and its instrument, tested it on 200 simulated "
                           "datasets, and explained the wrong-sign price effect", 3),
    ("E", "Deck (Elena)", "[Elena: one line on how AI helped with the deck]", 1),
]
LINE_H, ROW_GAP = 0.235, 0.10   # inches per 14-pt line; space between AI rows
LIMITS = [  # (bold head, rest), two lines each at 14 pt
    ("We can bound the price effect, not pin it down:", "only PF's own timing gives a usable answer"),
    ("Visits aren't members or revenue,", "and only new members paid more; existing members kept $10"),
    ("Where leavers go is indicative:", "σ is significant only at 10%; budget rivals get 7–36% of leavers"),
    ("Few markets for the differences:", "the borough result rests on 4 counties; income is a 5-year average"),
    ("Short run, two states, base price:", "about two years in CT + NY; Black Card, fees and promos left out"),
]


def slide_9(prs) -> None:
    notes = (
        "We scoped the questions ourselves: how price-sensitive is budget-gym demand, and where do PF's lost "
        "customers go? AI then helped specify the methods and write the code, and every part used it mostly for "
        "code and for checking. What made the results trustworthy wasn't the AI but the checks around it: "
        "simulated data with known answers, Coley's pyfixest cross-check, Mo's independent reviewer and "
        "re-implementation of the first stage, Holly's checks after every merge, and each handover reviewed by "
        "the teammate who used it.\n\n"
        "In the demand model, Claude helped specify the nested logit (the nests, the rival-club instrument, and the "
        "fixed effects) and wrote the estimator, which we tested on 200 simulated datasets with known answers before "
        "running it on real data. When the price coefficient came out with the wrong sign, it traced that to chains "
        "raising prices while demand was growing rather than forcing a cleaner number, which is why slide 8 shows the "
        "price effect as an upper bound. Building the merged panel, a check after every merge found 62 duplicate "
        "club records in Advan.\n\n"
        "AI also got things wrong with confidence. Part C's first script would have dropped every Connecticut "
        "club with only a warning; checking it against the real files' columns caught that before it ran. It also "
        "took an unpublished Census file's error for a block; a recheck two days later found the data we needed "
        "was available.\n\n"
        "The limits on the right are about the data and the analysis, not the AI: we can bound PF's loss but not "
        "pin it down, we measure visits rather than members or revenue, the substitution split is only indicative, "
        "the market-level differences rest on few markets, and we see only two years in two states.\n\n"
        "Prompt logs: partA_prices/AI_LOG.md, partB_visits/HANDOFF.md, partC_markets/AI_LOG.md, "
        "partD_model/_out/D_slides_7_8_draft.md. Tools: Claude Code (Anthropic), Antigravity (Google).")
    s = new_slide(prs, "AI & LIMITATIONS", "How did we use AI, and what can't our data tell us?", notes)

    box(s, 0.5, 1.62, 12.33, 0.82, LAVENDER, name="Approach card")
    tag(s, 0.70, 1.88, 1.30, "OUR RULE")
    text(s, 2.25, 1.62, 10.38, 0.82, [[
        ("We scoped the questions; AI helped specify the methods and write the code. ", {"size": 17}),
        ("Every result was checked by a test, simulated data or a teammate.", {"size": 17, "bold": True})]],
        anchor=MSO_ANCHOR.MIDDLE, name="Approach text")

    lx, rx, colw = 0.5, 6.83, 6.0
    tag(s, lx, 2.68, 1.75, "HOW WE USED AI")
    y = 3.12
    for b, part, line, n_lines in AI_ROWS:
        badge(s, lx, y, b)
        placeholder = line.startswith("[")
        text(s, lx + 0.5, y - 0.04, colw - 0.5, n_lines * LINE_H + 0.05, [[
            (f"{part}: ", {"bold": True}),
            (line, {"italic": placeholder, "color": GRAY if placeholder else INK})]], name=f"AI row {b}")
        y += max(n_lines * LINE_H, 0.36) + ROW_GAP
    assert y - ROW_GAP < 6.05, f"AI rows run to {y - ROW_GAP:.2f} in, into the yellow note at 6.15 in"
    box(s, lx, 6.15, colw, 0.70, YELLOW, line=GOLD, name="AI mistakes note")
    text(s, lx + 0.18, 6.15, colw - 0.36, 0.70, [[
        ("AI was wrong with confidence: ", {"bold": True}),
        ("our first script would have silently dropped every CT club. A check against the real files caught it.",
         {})]],
        anchor=MSO_ANCHOR.MIDDLE, name="AI mistakes text")

    tag(s, rx, 2.68, 1.35, "LIMITATIONS")
    for i, (head, line) in enumerate(LIMITS):
        y = 3.12 + i * 0.75
        badge(s, rx, y, str(i + 1))
        text(s, rx + 0.5, y - 0.04, colw - 0.5, 0.52, [[(head + " ", {"bold": True}), (line, {})]],
             name=f"Limitation {i + 1}")



def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template-from", type=Path, help="Coley's B_slides_4_5.pptx, to rebuild the empty template")
    args = ap.parse_args()
    if args.template_from:
        make_template(args.template_from)
    assert TEMPLATE.exists(), f"{TEMPLATE} missing: run with --template-from path/to/B_slides_4_5.pptx"
    t = results()
    prs = Presentation(str(TEMPLATE))
    slide_6(prs, t)
    slide_6_backup(prs, t)
    slide_9(prs)
    out = OUT / "C_slides_6_9.pptx"
    prs.save(str(out))
    print(f"Wrote {out.relative_to(ROOT)} ({len(prs.slides)} slides: 6, 6 backup, 9)")


if __name__ == "__main__":
    main()
