// Role D: slides 7-8 as a PowerPoint draft for Elena's deck (same frame and theme as Mo's a4_slides.js).
// Text follows partD_model/_out/D_slides_7_8_draft.md; chart from d4_diversion.py (slide version).
// Run from the repo root: node partD_model/src/d5_slides.js   (needs pptxgenjs; APPLY_THEME=<path to apply_theme.js>
// optionally writes the theme colors into the file)
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const CHART = path.join(ROOT, "partD_model", "_out", "d4_diversion_slide.png");
const OUT = process.env.OUT || path.join(ROOT, "partD_model", "_out", "D_slides_7_8.pptx");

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
pres.author = "Holly Briffa";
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

let shapeId = 2;
const nm = (kind) => `${kind} ${shapeId++}`;
const T = (slide, text, opts) => slide.addText(text, { isTextBox: true, margin: 0, color: C.text1,
  objectName: nm("TextBox"), ...opts });
const b = (text, o = {}) => ({ text, options: { bullet: true, breakLine: true, ...o } });
const sub = (text, o = {}) => ({ text, options: { bullet: true, indentLevel: 1, breakLine: true, fontSize: 14, ...o } });

// ---- Slide 7: the model -----------------------------------------------------------------------------------------
const s7 = pres.addSlide({ masterName: "Title Only" });
s7.addText("We model each county's adults choosing a budget gym, a premium gym, or no chain gym", { placeholder: "title" });

// Choice tree (left)
const box = (slide, x, y, w, h, fill, lines, color) => {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill },
    line: { color: fill }, objectName: nm("Rectangle") });
  T(slide, lines, { x: x + 0.12, y: y + 0.08, w: w - 0.24, h: h - 0.16, align: "center", valign: "middle",
    color, fontSize: 14 });
};
const line = (slide, x1, y1, x2, y2) => slide.addShape(pres.shapes.LINE, {
  x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1) || 0.001, h: Math.abs(y2 - y1) || 0.001,
  flipH: x2 < x1, line: { color: "8C8C8C", width: 1.25 }, objectName: nm("Straight Connector") });

const rootX = 1.85, rootY = 1.75, rootW = 3.6, rootH = 0.6;
box(s7, rootX, rootY, rootW, rootH, C.accent1, [{ text: "Adults in a county, each month", options: { bold: true } }],
  C.background1);
const kids = [
  { x: 0.6, title: "Budget (≤ $25)", body: "PF, Crunch, Blink, Edge, Retro" },
  { x: 2.75, title: "Premium (> $25)", body: "LA Fitness, Equinox, Life Time, NYSC, Orangetheory, +3" },
  { x: 4.9, title: "No chain gym", body: "No gym or an independent" },
];
const kidY = 2.95, kidW = 1.95, kidH = 1.45;
for (const k of kids) {
  line(s7, rootX + rootW / 2, rootY + rootH, k.x + kidW / 2, kidY);
  const outside = k.title === "No chain gym";
  box(s7, k.x, kidY, kidW, kidH, outside ? C.background2 : C.background2, [
    { text: k.title, options: { bold: true, breakLine: true } },
    { text: k.body, options: { fontSize: 12, color: C.text2 } },
  ], C.text1);
}
T(s7, "Segments (nests) fixed per chain from its Jan 2024 price", { x: 0.6, y: 4.5, w: 6.25, h: 0.3, fontSize: 12,
  color: C.text2, italic: true });

// Estimating equation (left, below the tree)
s7.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 5.05, w: 6.25, h: 1.25, fill: { color: C.background2 },
  line: { color: C.background2 }, objectName: nm("Rectangle") });
T(s7, [
  ...[["ln(s", {}], ["j", { subscript: true }], [") − ln(s", {}], ["0", { subscript: true }],
    [") = −α·price + σ·ln(s", {}], ["j|segment", { subscript: true }], [") + β·ln(clubs) + FE", { breakLine: true }]]
    .map(([text, o]) => ({ text, options: { bold: true, ...o } })),
  { text: "σ (0 to 1): how much more people switch within a segment than across segments",
    options: { fontSize: 13, color: C.text2 } },
], { x: 0.8, y: 5.15, w: 5.85, h: 1.05, fontSize: 15, valign: "middle", paraSpaceAfter: 8 });

// Bullets (right)
T(s7, [
  b("Market: county × month, 51 markets × 44 months, 13 chains (7,792 observations)"),
  b("Members = Advan visits ÷ visits per member (from PF and Life Time filings); share = members ÷ adults"),
  b("A gym's share of its segment is endogenous: popular gyms have high shares and unobserved quality"),
  b("Instrument: rival clubs in the same segment and county, which split the segment"),
  b("Tested on 200 simulated datasets first: 2SLS recovers the true σ; OLS overstates it",
    { breakLine: false }),
], { x: 7.35, y: 1.75, w: 5.4, h: 4.6, fontSize: 16, valign: "top", paraSpaceAfter: 10 });

T(s7, "Sources: Advan foot traffic (Yale Dewey); chain websites and SEC filings; ACS 5-year.",
  { x: 0.6, y: 6.95, w: 12.1, h: 0.3, fontSize: 10, color: C.text2 });

s7.addNotes(
  "We turn foot traffic into a demand system. Each month, adults in a county choose a budget chain, a premium chain, "
  + "or neither. The nested logit lets substitution be stronger within a segment: if Planet Fitness gets more "
  + "expensive, its members are more likely to try Crunch than Equinox, and sigma measures how much more."
  + "\n\nThe share of a gym within its segment is endogenous, because a gym that's popular for reasons we don't see "
  + "has a high share for the same reason. We instrument it with the number of rival clubs in the same segment and "
  + "county: more rivals mechanically split the segment."
  + "\n\nBefore touching the real data we simulated 200 datasets with known answers. Our 2SLS code recovers them, "
  + "while plain OLS overstates sigma, as in class.");

// ---- Slide 8: estimates and diversion ---------------------------------------------------------------------------
const s8 = pres.addSlide({ masterName: "Title Only" });
s8.addText("Demand barely reacts to PF's price; most of the few who leave stop using a chain gym",
  { placeholder: "title" });

// Two stat callouts (left, top)
const stat = (x, big, small) => {
  s8.addShape(pres.shapes.RECTANGLE, { x, y: 1.75, w: 3.0, h: 1.75, fill: { color: C.background2 },
    line: { color: C.background2 }, objectName: nm("Rectangle") });
  T(s8, big, { x: x + 0.2, y: 1.85, w: 2.6, h: 0.75, fontSize: 40, bold: true, color: C.accent2, valign: "middle" });
  T(s8, small, { x: x + 0.2, y: 2.6, w: 2.6, h: 0.8, fontSize: 13, color: C.text1, valign: "top" });
};
stat(0.6, "≥ −0.05", "PF price elasticity (95% bound): $10 → $15 cost at most 1.6% of members");
stat(3.85, "18%", "of members PF loses go to budget rivals (range 7–36%, depending on σ)");

// Estimates table (left, bottom)
const head = (text) => ({ text, options: { bold: true, color: C.background1, fill: { color: C.accent1 } } });
const cell = (text, o = {}) => ({ text, options: { ...o } });
const rows = [
  [head("Nested logit"), head("OLS"), head("2SLS (main)"), head("PF timing¹")],
  [cell("σ (nesting)", { bold: true }), cell("0.54 (0.06)"), cell("0.30 (0.17)", { bold: true }), cell("–")],
  [cell("α (per $)", { bold: true }), cell("wrong sign"), cell("wrong sign"), cell("≈ 0 (SE 0.002)", { bold: true })],
  [cell("First-stage F", { bold: true }), cell("–"), cell("15.6"), cell("–")],
];
s8.addTable(rows, { x: 0.6, y: 3.8, w: 6.25, colW: [1.55, 1.4, 1.55, 1.75], fontSize: 14, color: C.text1,
  valign: "middle", border: { type: "solid", pt: 0.75, color: "BFC7C4" }, margin: [0.06, 0.08, 0.06, 0.08],
  rowH: [0.45, 0.45, 0.45, 0.45], objectName: nm("Table") });
T(s8, "¹ Brand × month and brand × county fixed effects leave only PF's NY-area timing and state-specific price "
  + "changes, as in the event study (slide 5). Other columns: brand and month fixed effects. SEs clustered by county.",
  { x: 0.6, y: 5.95, w: 6.25, h: 0.75, fontSize: 11, color: C.text2, valign: "top" });

// Chart (right)
const chartW = 5.65, chartH = chartW * 1836 / 2244;
s8.addImage({ path: CHART, x: 7.1, y: 1.7, w: chartW, h: chartH, objectName: nm("Picture"),
  altText: "Bar chart: of members Planet Fitness loses to a price increase, the nested logit sends 69% to no chain "
    + "gym, 18% to other budget chains and 13% to premium chains; a plain logit gives 78%, 7% and 15%." });

T(s8, "Sources: Advan foot traffic (Yale Dewey); chain websites and SEC filings; ACS 5-year; team estimates.",
  { x: 0.6, y: 6.95, w: 12.1, h: 0.3, fontSize: 10, color: C.text2 });

s8.addNotes(
  "Two results. First, price: once we remove each chain's own demand trend, the price coefficient is essentially "
  + "zero, and its confidence interval caps Planet Fitness's elasticity at about -0.05. A 50% higher price for new "
  + "members cost at most about 1.6% of members, which matches the event study. In simpler specifications the price "
  + "coefficient even has the wrong sign, because chains raise prices when their demand is growing. That's the "
  + "endogeneity problem from class, and it's why we rely on PF's staggered timing."
  + "\n\nSecond, substitution: sigma = 0.3 means people switch more within the budget segment than a plain logit "
  + "allows, so budget rivals would pick up 18% of PF's lost members, not 7%. Most would leave chain gyms entirely. "
  + "Diversion ratios depend on sigma and shares, not on the price coefficient, so this holds even though alpha is "
  + "about zero. Sigma is only significant at 10% and turns negative with tighter fixed effects, so treat the split "
  + "as indicative.\n\nBackup: full table in partD_model/_out/d3_estimates.md.");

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
  // Folder entries in the ZIP can stop the file opening through OneDrive / Teams
  for (const [name, entry] of Object.entries(zip.files)) if (entry.dir) delete zip.files[name]; // entry only, not its contents
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(`wrote ${path.relative(ROOT, OUT)}`);
})();
