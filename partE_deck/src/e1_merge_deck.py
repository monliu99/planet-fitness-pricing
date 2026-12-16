"""Merge the team's slide files into one deck (Role E).

Base: Coley's B_slides_4_5.pptx (its theme, master and "B_CONTENT" layout, which prints the Advan source
line). Slides from Holly's decks (her slides 7-9 and the Coley-style version of Mo's slides 2-3) are put on
a copy of their own "Title Only" layout, because they carry their own source line. Their theme numbers the
same colors in a different order, so their theme-color references are renamed to keep every color as is.

Output: partE_deck/_out/merged_raw.pptx, which e2_finish_deck.py turns into the final deck.
Run from the repo root: python partE_deck/src/e1_merge_deck.py
"""

import re
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "partE_deck/_out/merged_raw.pptx"

A = ROOT / "partE_deck/inputs/A_slides_2_3_coley_style.pptx"  # from branch holly-mo-coley-style (issue #17)
B = ROOT / "partB_visits/_out/B_slides_4_5.pptx"
C = ROOT / "partC_markets/_out/C_slides_6_9.pptx"
D = ROOT / "partD_model/_out/D_slides_7_8_coley_style.pptx"

# (source deck, slide number in that deck). Slide 1 (title) and slide 11 (takeaways) are added by e2.
ORDER = [
    (A, 1), (A, 2),          # 2-3  background, data
    (B, 1), (B, 2),          # 4-5  event study
    (C, 1),                  # 6    heterogeneity
    (D, 1), (D, 2), (D, 3),  # 7-9  model setup, model question, model answer
    (C, 3),                  # 10   AI and limitations
    (C, 2),                  # backup: heterogeneity table
]

# Holly's theme -> Coley's theme, same colors (red, yellow note, gold, gray)
HOLLY_TO_COLEY = {"accent2": "accent3", "accent3": "accent6", "accent4": "accent2", "accent6": "accent4"}
OWN_SOURCE_LINE = {A, D}  # decks whose slides draw their own source line

NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
SLIDE_CT = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"
NOTES_CT = "application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"
LAYOUT_CT = "application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"
REL_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"


def remap_colors(xml: str) -> str:
    return re.sub(r'(<a:schemeClr val=")(accent[2346])(")',
                  lambda m: m.group(1) + HOLLY_TO_COLEY[m.group(2)] + m.group(3), xml)


def rels_targets(rels: str) -> list[tuple[str, str, str]]:
    return re.findall(r'<Relationship Id="([^"]+)" Type="([^"]+)" Target="([^"]+)"', rels)


def main() -> None:
    tmp = Path(tempfile.mkdtemp())
    base = tmp / "base"
    zipfile.ZipFile(B).extractall(base)
    srcs = {}
    for deck in {A, B, C, D}:
        d = tmp / deck.stem
        zipfile.ZipFile(deck).extractall(d)
        srcs[deck] = d

    # Start from an empty slide list: remove the base's own slides and notes (they are re-added from ORDER)
    for sub in ["ppt/slides", "ppt/notesSlides"]:
        shutil.rmtree(base / sub)
        (base / sub / "_rels").mkdir(parents=True)
    ct = (base / "[Content_Types].xml").read_text(encoding="utf-8")
    ct = re.sub(r'<Override PartName="/ppt/(slides|notesSlides)/[^"]+"[^>]*/>', "", ct)

    # Add Holly's "Title Only" layout (same as B_CONTENT without the source line) as slideLayout3
    shutil.copy(srcs[D] / "ppt/slideLayouts/slideLayout2.xml", base / "ppt/slideLayouts/slideLayout3.xml")
    (base / "ppt/slideLayouts/_rels/slideLayout3.xml.rels").write_text(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="rId1" Type="{NS_REL}/slideMaster" Target="../slideMasters/slideMaster1.xml"/>'
        f'</Relationships>', encoding="utf-8")
    ct = ct.replace("</Types>", f'<Override PartName="/ppt/slideLayouts/slideLayout3.xml" ContentType="{LAYOUT_CT}"/></Types>')
    mrels_p = base / "ppt/slideMasters/_rels/slideMaster1.xml.rels"
    mrels = mrels_p.read_text(encoding="utf-8")
    mrels = mrels.replace("</Relationships>",
                          f'<Relationship Id="rIdTitleOnly" Type="{NS_REL}/slideLayout" '
                          f'Target="../slideLayouts/slideLayout3.xml"/></Relationships>')
    mrels_p.write_text(mrels, encoding="utf-8")
    master_p = base / "ppt/slideMasters/slideMaster1.xml"
    master = master_p.read_text(encoding="utf-8")
    ids = [int(x) for x in re.findall(r'<p:sldLayoutId id="(\d+)"', master)]
    master = master.replace("</p:sldLayoutIdLst>",
                            f'<p:sldLayoutId id="{max(ids) + 1}" r:id="rIdTitleOnly"/></p:sldLayoutIdLst>')
    master_p.write_text(master, encoding="utf-8")

    # Copy each slide, its pictures and its speaker notes
    pres_rels_p = base / "ppt/_rels/presentation.xml.rels"
    pres_rels = re.sub(rf'<Relationship Id="[^"]+" Type="{REL_SLIDE}" Target="[^"]+"/>', "",
                       pres_rels_p.read_text(encoding="utf-8"))
    sld_ids = []
    for k, (deck, n) in enumerate(ORDER, start=1):
        src = srcs[deck]
        tag = deck.stem.split("_")[0]  # A, B, C or D
        xml = (src / f"ppt/slides/slide{n}.xml").read_text(encoding="utf-8")
        if deck in OWN_SOURCE_LINE:
            xml = remap_colors(xml)
        (base / f"ppt/slides/slide{k}.xml").write_text(xml, encoding="utf-8")

        new_rels = []
        for rid, typ, target in rels_targets((src / f"ppt/slides/_rels/slide{n}.xml.rels").read_text(encoding="utf-8")):
            kind = typ.rsplit("/", 1)[1]
            if kind == "slideLayout":
                target = "../slideLayouts/slideLayout3.xml" if deck in OWN_SOURCE_LINE else "../slideLayouts/slideLayout2.xml"
            elif kind == "image":
                name = f"{tag}_{Path(target).name}"
                shutil.copy(src / "ppt/media" / Path(target).name, base / "ppt/media" / name)
                target = f"../media/{name}"
            elif kind == "notesSlide":
                nsrc = Path(target).name
                nxml = (src / "ppt/notesSlides" / nsrc).read_text(encoding="utf-8")
                (base / f"ppt/notesSlides/notesSlide{k}.xml").write_text(nxml, encoding="utf-8")
                (base / f"ppt/notesSlides/_rels/notesSlide{k}.xml.rels").write_text(
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    f'<Relationship Id="rId1" Type="{NS_REL}/notesMaster" Target="../notesMasters/notesMaster1.xml"/>'
                    f'<Relationship Id="rId2" Type="{NS_REL}/slide" Target="../slides/slide{k}.xml"/>'
                    '</Relationships>', encoding="utf-8")
                ct = ct.replace("</Types>", f'<Override PartName="/ppt/notesSlides/notesSlide{k}.xml" ContentType="{NOTES_CT}"/></Types>')
                target = f"../notesSlides/notesSlide{k}.xml"
            else:
                raise ValueError(f"{deck.name} slide {n}: unexpected relationship {typ}")
            new_rels.append(f'<Relationship Id="{rid}" Type="{typ}" Target="{target}"/>')
        (base / f"ppt/slides/_rels/slide{k}.xml.rels").write_text(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(new_rels) + "</Relationships>", encoding="utf-8")
        ct = ct.replace("</Types>", f'<Override PartName="/ppt/slides/slide{k}.xml" ContentType="{SLIDE_CT}"/></Types>')
        pres_rels = pres_rels.replace("</Relationships>",
                                      f'<Relationship Id="rIdS{k}" Type="{REL_SLIDE}" Target="slides/slide{k}.xml"/></Relationships>')
        sld_ids.append(f'<p:sldId id="{255 + k}" r:id="rIdS{k}"/>')

    # Drop the base's own pictures (all slides now point at the renamed copies)
    for f in (base / "ppt/media").iterdir():
        if not f.name[:2] in {"A_", "B_", "C_", "D_"}:
            f.unlink()

    pres_rels_p.write_text(pres_rels, encoding="utf-8")
    (base / "[Content_Types].xml").write_text(ct, encoding="utf-8")
    pres_p = base / "ppt/presentation.xml"
    pres = pres_p.read_text(encoding="utf-8")
    pres = re.sub(r"<p:sldIdLst>.*?</p:sldIdLst>", "<p:sldIdLst>" + "".join(sld_ids) + "</p:sldIdLst>", pres, flags=re.S)
    pres_p.write_text(pres, encoding="utf-8")
    app_p = base / "docProps/app.xml"
    app_p.write_text(re.sub(r"<Slides>\d+</Slides>", f"<Slides>{len(ORDER)}</Slides>",
                            app_p.read_text(encoding="utf-8")), encoding="utf-8")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.unlink(missing_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        # [Content_Types].xml first, as Office expects
        z.write(base / "[Content_Types].xml", "[Content_Types].xml")
        for f in sorted(base.rglob("*")):
            if f.is_file() and f.name != "[Content_Types].xml":
                z.write(f, f.relative_to(base).as_posix())
    shutil.rmtree(tmp)
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(ORDER)} slides")


if __name__ == "__main__":
    main()
