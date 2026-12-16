// Role A: slides 2-3 as a PowerPoint draft for Elena's deck.
// Text follows partA_prices/_out/A_slides_2_3_draft.md; chart from a4_price_timeline.py (slide version).
// Run from the repo root: node partA_prices/src/a4_slides.js   (needs pptxgenjs; APPLY_THEME=<path to apply_theme.js>
// optionally writes the theme colors into the file)
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const CHART = path.join(ROOT, "partA_prices", "_out", "a4_price_timeline_slide.png");
const OUT = path.join(ROOT, "partA_prices", "_out", "A_slides_2_3.pptx");

const THEME = {
  name: "Office Theme",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "111111", lt1: "FFFFFF", dk2: "555555", lt2: "EEF1F0",
    accent1: "6B817A", accent2: "CF715C", accent3: "5B7FA3", accent4: "C49A3A", accent5: "8A6D8F", accent6: "8C8C8C",
    hlink: "5B7FA3", folHlink: "8A6D8F",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "Mo Liu";
pres.company = "";
pres.subject = "";
pres.title = "Planet Fitness pricing";
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "Title Only",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 12.1, h: 1.0, fontSize: 28, bold: true,
      color: C.text1, valign: "top", align: "left", margin: 0 }, text: "Click to add title" } },
  ],
});

let shapeId = 2; // PowerPoint-style shape names ("TextBox 3", "Picture 4")
const nm = (kind) => `${kind} ${shapeId++}`;
const T = (slide, text, opts) => slide.addText(text, { isTextBox: true, margin: 0, color: C.text1,
  objectName: nm("TextBox"), ...opts });

// ---- Slide 2: background + natural experiment ------------------------------------------------------------------
const s2 = pres.addSlide({ masterName: "Title Only" });
s2.addText("Planet Fitness raised its $10 price by 50%, at two different times in two places", { placeholder: "title" });

const chartW = 7.55, chartH = chartW * 1610 / 2356;
s2.addImage({ path: CHART, x: 0.5, y: 1.55, w: chartW, h: chartH, objectName: nm("Picture"),
  altText: "Advertised monthly price by gym chain in CT and NY, 2023-2026, budget and premium panels. Planet Fitness "
    + "goes from $10 to $14.99 in the New York area in Jan 2024 and to $15 everywhere in July 2024." });

const b = (text, o = {}) => ({ text, options: { bullet: true, breakLine: true, ...o } });
const sub = (text, o = {}) => ({ text, options: { bullet: true, indentLevel: 1, breakLine: true, fontSize: 15, ...o } });
T(s2, [
  b("Classic card was $10 a month from 1998 until 2024"),
  b("Price went up for new members in two steps:"),
  sub("NY area: $14.99 test from mid-Dec 2023 (over half of our PF clubs)"),
  sub("Rest of CT + NY: $15 from June 28, 2024"),
  b("Even at $15, PF is still near the bottom of the market"),
  b("We expect a small effect on visits, since existing members kept $10 and most members (62–68%) are on the "
    + "$24.99 Black Card", { breakLine: false }),
], { x: 8.45, y: 1.75, w: 4.3, h: 4.9, fontSize: 16, valign: "top", paraSpaceAfter: 9 });

T(s2, "Sources: Planet Fitness earnings calls (Q4 2023, Q2 2024) and Q3 2026 release; CBS News; Fortune (May 2024); "
  + "archived chain websites.", { x: 0.6, y: 6.95, w: 12.1, h: 0.3, fontSize: 10, color: C.text2 });

s2.addNotes(
  "Planet Fitness kept its Classic price at $10 for 26 years, so the 2024 increase is a rare and well-documented "
  + "price change. The company also tested $14.99 in the New York area six months before the national change, which "
  + "lets us compare clubs that faced the new price with clubs that didn't yet. Only new members paid more, though, "
  + "and most members are on the Black Card, so we expect a smaller effect on visits than the 50% headline suggests."
  + "\n\nThe NY area also tested a $29.99 Black Card from June 28, 2024, which is why Coley's cleanest NY comparison "
  + "is January to June 2024.");

// ---- Slide 3: data and key assumptions ---------------------------------------------------------------------------
const s3 = pres.addSlide({ masterName: "Title Only" });
s3.addText("We measure demand with visits to 701 gyms in CT and NY, priced month by month", { placeholder: "title" });

const head = (text) => ({ text, options: { bold: true, color: C.background1, fill: { color: C.accent1 } } });
const cell = (text, o = {}) => ({ text, options: { ...o } });
const rows = [
  [head(""), head("What we use"), head("Main assumption")],
  [cell("Visits", { bold: true }),
    cell("Advan foot traffic (phone location data, via Yale's Dewey access): 701 clubs of 13 chains after removing "
      + "duplicate listings, Feb 2023 to Sep 2026; 204 are Planet Fitness"),
    cell("Visits move with how many people belong to each gym")],
  [cell("Prices", { bold: true }),
    cell("Lowest advertised monthly price for a new member, by chain, county and month, from archived chain websites "
      + "and earnings calls"),
    cell("A price change counts from its first full month; some plans need a 12-month contract")],
  [cell("Members", { bold: true }),
    cell("Advan visits divided by a yearly factor from Planet Fitness and Life Time filings (Advan sees ~1.5 visits "
      + "per member a month)"),
    cell("CT and NY clubs are typical of each chain's national average")],
  [cell("Markets", { bold: true }),
    cell("51 markets by month: 42 NY counties and 9 CT planning regions"),
    cell("Market size is the adult population (we also check twice that); prices differ by county")],
];
s3.addTable(rows, { x: 0.6, y: 1.7, w: 12.1, colW: [1.6, 5.6, 4.9], fontSize: 15, color: C.text1, valign: "middle",
  border: { type: "solid", pt: 0.75, color: "BFC7C4" }, margin: [0.09, 0.12, 0.09, 0.12], rowH: [0.5, 1.0, 1.0, 1.0, 0.85],
  objectName: nm("Table") });

T(s3, "Limits: visits are not revenue; prices leave out promotions and annual fees; franchise chains (Anytime, Snap, "
  + "Crunch, Gold's) set prices club by club, so we use a typical club's price.", { x: 0.6, y: 6.6, w: 12.1, h: 0.5,
  fontSize: 12, color: C.text2 });

s3.addNotes(
  "Advan counts phone visits, not members, so the main assumption is how we turn one into the other. We divide "
  + "the typical number of Advan visits per club by members per club from Planet Fitness's and Life Time's filings, "
  + "separately for each year, because Advan's sample grows over time while members per club stay flat. Advan sees "
  + "about 1.4 to 1.7 visits per PF member a month and 1.0 to 1.4 for Life Time, far fewer than the 11 a month Life "
  + "Time reports.\n\nWhere a chain's price history has gaps, we carry the nearest observed price forward or back."
  + "\n\nPrices are by county because PF's New York-area test covered over half of our PF clubs in early 2024, "
  + "so one chain-wide price would be wrong for them.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  // pptxgenjs names the title placeholder "Text 0" and adds a "DEFAULT" layout; use PowerPoint's own names
  const JSZip = require("jszip");
  const fs = require("fs");
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  for (const f of Object.keys(zip.files).filter((f) => /^ppt\/(slides|slideLayouts)\/[^/]+\.xml$/.test(f))) {
    const xml = await zip.file(f).async("string");
    zip.file(f, xml.replace(/name="Text 0"/g, 'name="Title 1"').replace(/name="DEFAULT"/g, 'name="Blank"'));
  }
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(`wrote ${path.relative(ROOT, OUT)}`);
})();
