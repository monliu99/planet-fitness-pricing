// Role D: model slide + slides 7-8 in the style of Coley's B_slides_4_5.pptx (purple tags, hypothesis card, numbered
// method, findings with charts, stat cards, conclusion card). Charts from d6_charts_coley_style.py.
// Run from the repo root: node partD_model/src/d6_slides_coley_style.js   (needs pptxgenjs; APPLY_THEME=<path to
// apply_theme.js> optionally writes the theme colors into the file; OUT=<path> overrides the output file)
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..", "..");
const OUTDIR = path.join(ROOT, "partD_model", "_out");
const OUT = process.env.OUT || path.join(OUTDIR, "D_slides_7_8_coley_style.pptx");

// Coley's colors: purple tags, lavender cards, red bound, yellow note
const THEME = {
  name: "Office Theme",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1B1A", lt1: "FFFFFF", dk2: "555555", lt2: "F3EEF8",
    accent1: "5B2A86", accent2: "C0392B", accent3: "FFF1C2", accent4: "E0A800", accent5: "C3B1D9", accent6: "8C8C8C",
    hlink: "5B2A86", folHlink: "8A6D8F",
  },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in, as Coley's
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
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.72, w: 12.33, h: 0.75, fontSize: 30,
      bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "Click to add title" } },
  ],
});

let shapeId = 2;
const nm = (kind) => `${kind} ${shapeId++}`;
const T = (slide, text, opts) => slide.addText(text, { isTextBox: true, margin: 0, color: C.text1,
  objectName: nm("TextBox"), ...opts });
const pill = (slide, x, y, w, h, text) => {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: h / 2, fill: { color: C.accent1 },
    line: { color: C.accent1 }, objectName: nm("Tag") });
  T(slide, text, { x, y, w, h, align: "center", valign: "middle", fontSize: 12, bold: true, color: C.background1,
    charSpacing: 1 });
};
const card = (slide, x, y, w, h, fill, line, lineW = 1) => slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
  x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: line, width: lineW }, objectName: nm("Card") });
const source = (slide) => T(slide, "Source: Advan Weekly Patterns Plus foot traffic via Dewey (CT + NY gyms, Feb 2023 – "
  + "Sep 2026); chain prices from archived websites and earnings calls; members per club from SEC filings; adults and "
  + "income from ACS 5-year. Team estimates.", { x: 0.5, y: 6.95, w: 12.33, h: 0.4, fontSize: 11, color: C.text2,
  valign: "top" });

// ---- Model slide (before slide 7): nests, sigma and the estimating equation, as in the class deck ----------------
const badge = (slide, x, y, n, head, note, w = 5.6) => {
  slide.addShape(pres.shapes.OVAL, { x, y, w: 0.36, h: 0.36, fill: { color: C.accent1 }, line: { color: C.accent1 },
    objectName: nm("Badge") });
  T(slide, String(n), { x, y, w: 0.36, h: 0.36, align: "center", valign: "middle", fontSize: 14, bold: true,
    color: C.background1 });
  const runs = [{ text: head, options: { bold: true } }];
  if (note) runs.push({ text: "  " + note, options: { color: C.text2, fontSize: 13 } });
  T(slide, runs, { x: x + 0.5, y: y - 0.04, w, h: 0.44, fontSize: 16, valign: "middle" });
};
const sm = pres.addSlide({ masterName: "Title Only" });
pill(sm, 0.5, 0.3, 2.85, 0.32, "PART D · DEMAND MODEL");
sm.addText("How we model gym choice: a nested logit", { placeholder: "title" });

// 1. The nests (choice tree)
badge(sm, 0.5, 1.68, 1, "We group gyms into nests", "(by each chain's Jan 2024 price)");
const root = { x: 1.6, y: 2.22, w: 3.85, h: 0.52 };
const kidY = 3.2, kidW = 1.94, kidH = 1.5;
const kids = [
  { x: 0.5, fill: C.background2, line: C.background2, runs: [
    { text: "Budget (≤ $25)", options: { bold: true, fontSize: 14, breakLine: true } },
    { text: "Planet Fitness", options: { bold: true } }, { text: ", Crunch, Blink, Edge, Retro" }] },
  { x: 2.55, fill: C.background2, line: C.background2, runs: [
    { text: "Premium (> $25)", options: { bold: true, fontSize: 14, breakLine: true } },
    { text: "LA Fitness, Equinox, Life Time, NYSC, Orangetheory, Anytime, Gold's, Snap" }] },
  { x: 4.6, fill: C.background1, line: C.accent5, runs: [
    { text: "No chain gym", options: { bold: true, fontSize: 14, breakLine: true } },
    { text: "No gym, or an independent gym (outside option)" }] },
];
for (const k of kids) {
  const x1 = root.x + root.w / 2, y1 = root.y + root.h, x2 = k.x + kidW / 2, y2 = kidY;
  sm.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: y1, w: Math.abs(x2 - x1) || 0.001, h: y2 - y1,
    flipH: x2 < x1, line: { color: C.accent5, width: 1.5 }, objectName: nm("Straight Connector") });
  card(sm, k.x, kidY, kidW, kidH, k.fill, k.line, 1.25);
  T(sm, k.runs, { x: k.x + 0.1, y: kidY + 0.08, w: kidW - 0.2, h: kidH - 0.16, align: "center", valign: "middle",
    fontSize: 12 });
}
card(sm, root.x, root.y, root.w, root.h, C.accent1, C.accent1);
T(sm, "Adults in a county, each month", { x: root.x, y: root.y, w: root.w, h: root.h, align: "center",
  valign: "middle", fontSize: 15, bold: true, color: C.background1 });

// 2. Sigma
badge(sm, 6.95, 1.68, 2, "The data estimate how much the nests matter");
card(sm, 6.95, 2.22, 5.88, 2.48, C.background2, C.background2);
T(sm, "0 ≤ σ < 1", { x: 7.2, y: 2.35, w: 5.4, h: 0.6, fontSize: 30, bold: true, color: C.accent1, valign: "middle" });
T(sm, [
  { text: "σ = 0: ", options: { bold: true } },
  { text: "plain logit. PF's lost members spread over all gyms in proportion to their size.", options: { breakLine: true } },
  { text: "Larger σ: ", options: { bold: true } },
  { text: "they switch more to gyms in the same nest, like Crunch and Blink.", options: { breakLine: true } },
  { text: "We choose the nests; the data estimate σ.", options: { italic: true, color: C.text2 } },
], { x: 7.2, y: 3.0, w: 5.4, h: 1.6, fontSize: 14, valign: "top", paraSpaceAfter: 6 });

// 3. Estimating equation with labels under each term
badge(sm, 0.5, 4.93, 3, "Market shares give a linear equation we can estimate", "(Berry inversion)", 11.5);
card(sm, 0.5, 5.42, 12.33, 1.43, C.background1, C.accent5, 1.25);
const sub = (text) => ({ text, options: { subscript: true } });
const terms = [
  { w: 2.35, runs: ["ln(s", sub("jm"), ") − ln(s", sub("0m"), ")"], label: "computed from observed shares" },
  { w: 0.32, runs: ["="] },
  { w: 1.5, runs: ["−α·price", sub("jm")], label: "price sensitivity" },
  { w: 0.32, runs: ["+"] },
  { w: 2.2, runs: ["σ·ln(s", sub("j|g,m"), ")"], label: "share within its nest; instrument: rival clubs in the nest" },
  { w: 0.32, runs: ["+"] },
  { w: 1.75, runs: ["β·ln(clubs", sub("jm"), ")"], label: "number of clubs" },
  { w: 0.32, runs: ["+"] },
  { w: 1.35, runs: ["FE"], label: "brand and month fixed effects" },
  { w: 0.32, runs: ["+"] },
  { w: 1.1, runs: ["ξ", sub("jm")], label: "unobserved appeal" },
];
let ex = 0.5 + (12.33 - terms.reduce((a, t) => a + t.w, 0)) / 2;
for (const t of terms) {
  T(sm, t.runs.map((r) => (typeof r === "string" ? { text: r } : r)), { x: ex, y: 5.5, w: t.w, h: 0.45,
    align: "center", valign: "middle", fontSize: 20, bold: true });
  if (t.label) {
    const bw = t.w - 0.12, bh = 0.13, cx = ex + t.w / 2, cy = 6.03;
    // a left brace turned 270 degrees is an underbrace; pptx rotates around the centre, so swap w and h
    sm.addShape(pres.shapes.LEFT_BRACE, { x: cx - bh / 2, y: cy - bw / 2, w: bh, h: bw, rotate: 270,
      line: { color: C.text2, width: 1 }, objectName: nm("Brace") });
    T(sm, t.label, { x: ex - 0.04, y: 6.13, w: t.w + 0.08, h: 0.66, align: "center", valign: "top", fontSize: 11,
      color: C.text2 });
  }
  ex += t.w;
}
source(sm);

sm.addNotes(
  "Before the results, here's the model, the nested logit from class. Each month, the adults in a county choose a "
  + "budget chain, a premium chain, or no chain gym, which is the outside option. We put each chain in a nest by its "
  + "January 2024 price: budget is $25 or less."
  + "\n\nWe choose the nests; the data estimate sigma, between 0 and 1. With sigma = 0 it's a plain logit, and PF's "
  + "lost members spread over all gyms in proportion to their size. A larger sigma means they switch more to gyms "
  + "in the same nest, like Crunch and Blink."
  + "\n\nAs in class, the Berry inversion turns market shares into a linear equation: the log share minus the log "
  + "outside share equals minus alpha times price, plus sigma times the log share within the nest, plus clubs, fixed "
  + "effects and unobserved appeal. The within-nest share contains that unobserved appeal, so we instrument it with "
  + "the number of rival clubs in the same nest and county.");

// ---- Slide 7: question, hypothesis, method, finding 1 ------------------------------------------------------------
const s7 = pres.addSlide({ masterName: "Title Only" });
pill(s7, 0.5, 0.3, 2.85, 0.32, "PART D · DEMAND MODEL");
s7.addText("When PF raises its price, who leaves, and where do they go?", { placeholder: "title" });

card(s7, 0.5, 1.62, 12.33, 0.82, C.background2, C.background2);
pill(s7, 0.7, 1.88, 1.3, 0.3, "HYPOTHESIS");
T(s7, [
  { text: "If budget gyms are close substitutes, PF's lost members should switch mostly to " },
  { text: "other budget chains", options: { bold: true } },
  { text: ", not to premium gyms or no gym." },
], { x: 2.25, y: 1.62, w: 10.38, h: 0.82, fontSize: 17, valign: "middle" });

pill(s7, 0.5, 2.68, 1.61, 0.3, "DATA & METHOD");
const steps = [
  ["Demand model", "Each month, a county's adults pick a budget chain (≤ $25), a premium chain or no chain gym. "
    + "Members = Advan visits ÷ visits per member."],
  ["Nested logit", "σ (0 to 1) measures how much more people switch within a segment than across. It sets where "
    + "PF's lost members go."],
  ["Instrument", "Rival clubs in the same segment and county, for a gym's share of its segment. Tested on 200 "
    + "simulated datasets first."],
];
steps.forEach(([head, body], i) => {
  const y = 3.16 + i * 1.22;
  s7.addShape(pres.shapes.OVAL, { x: 0.5, y, w: 0.36, h: 0.36, fill: { color: C.accent1 }, line: { color: C.accent1 },
    objectName: nm("Badge") });
  T(s7, String(i + 1), { x: 0.5, y, w: 0.36, h: 0.36, align: "center", valign: "middle", fontSize: 14, bold: true,
    color: C.background1 });
  T(s7, [{ text: head, options: { bold: true, breakLine: true } }, { text: body }],
    { x: 1.0, y: y - 0.02, w: 3.95, h: 1.15, fontSize: 14, valign: "top" });
});

pill(s7, 5.3, 2.68, 1.2, 0.3, "FINDING 1");
T(s7, "PF's price barely moves its membership", { x: 6.65, y: 2.66, w: 6.19, h: 0.34, fontSize: 15, bold: true,
  valign: "middle" });
s7.addImage({ path: path.join(OUTDIR, "d6_price_effect.png"), x: 5.3, y: 3.1, w: 7.44, h: 3.72,
  objectName: nm("Picture"), altText: "Estimated change in Planet Fitness members from $10 to $15 under five "
    + "specifications, with 95% ranges. Simple specifications give a wrong-signed increase of about 4 to 5%; using "
    + "only PF's staggered timing gives about 0, at most a 1.6% loss." });
source(s7);

s7.addNotes(
  "Question: if Planet Fitness raises its price, how many members leave, and where do they go? Hypothesis: if budget "
  + "gyms are close substitutes, PF's lost members should switch mostly to other budget chains."
  + "\n\nMethod: each month, the adults in a county choose a budget chain, a premium chain, or no chain gym. We turn "
  + "Advan visits into members with visits-per-member factors from PF's and Life Time's filings. The nested logit "
  + "lets people switch more within a segment than across; sigma, between 0 and 1, measures how much more. A gym's "
  + "share of its segment is endogenous, so we instrument it with the number of rival clubs in the same segment and "
  + "county. Before using real data we simulated 200 datasets with known answers: 2SLS recovers them, OLS overstates "
  + "sigma."
  + "\n\nFinding 1, the chart: each row is the change in PF members from $10 to $15 implied by one specification. "
  + "Simple specifications say PF gained members, the wrong sign, because chains raised prices while their demand "
  + "was growing; that's the price endogeneity problem from class. Our instrument is for sigma, not price, which is "
  + "why the 2SLS row still has the wrong sign; PF's staggered timing is what deals with price endogeneity. When we "
  + "keep only that timing, like the event study on slide 5, the effect is about zero, and at most a 1.6% loss.");

// ---- Slide 8: answer, finding 2, stat cards, conclusion ---------------------------------------------------------
const s8 = pres.addSlide({ masterName: "Title Only" });
pill(s8, 0.5, 0.3, 2.85, 0.32, "PART D · DEMAND MODEL");
s8.addText("Answer: few members leave, and most who do quit chain gyms", { placeholder: "title" });

pill(s8, 0.5, 1.62, 1.2, 0.3, "FINDING 2");
T(s8, "Budget rivals win more of PF's lost members than a plain logit says", { x: 1.84, y: 1.6, w: 6.3, h: 0.34,
  fontSize: 15, bold: true, valign: "middle" });
s8.addImage({ path: path.join(OUTDIR, "d6_diversion.png"), x: 0.5, y: 2.1, w: 7.02, h: 4.25, objectName: nm("Picture"),
  altText: "Bar chart of where Planet Fitness's lost members go: nested logit 69% no chain gym, 18% other budget "
    + "chains, 13% premium chains; plain logit 78%, 7% and 15%." });
// Footnote (professor's question: slide 8's wrong-sign price coefficient vs slide 9's diversion); sigma check in d7
T(s8, "Diversion = share of PF's lost members going to each option; the price coefficient cancels out, so it depends "
  + "only on σ and market shares. Plain logit = σ set to 0 (leavers split by market size), not the slide 8 "
  + "regression. σ is robust to price: 0.28 with price dropped vs 0.30.", { x: 0.5, y: 6.38, w: 7.85, h: 0.52,
  fontSize: 10, color: C.text2, valign: "top" });

const stat = (x, big, color, label) => {
  card(s8, x, 1.62, 2.07, 1.65, C.background2, C.background2);
  T(s8, big, { x: x + 0.18, y: 1.74, w: 1.71, h: 0.62, fontSize: 34, bold: true, color, valign: "middle" });
  T(s8, label, { x: x + 0.18, y: 2.36, w: 1.71, h: 0.86, fontSize: 14, valign: "top" });
};
stat(8.45, "18%", C.accent1, "of PF's lost members go to budget rivals (range 7–36%)");
stat(10.77, "≤ 1.6%", C.accent2, "of members PF could lose from $10 → $15");

card(s8, 8.45, 3.42, 4.38, 2.4, C.background1, C.accent1, 1.5);
pill(s8, 8.65, 3.6, 1.3, 0.3, "CONCLUSION");
T(s8, [
  { text: "Partly supported: ", options: { bold: true, color: C.accent1 } },
  { text: "budget rivals win 18% of PF's lost members, but most stop using a chain gym.", options: { breakLine: true } },
  { text: "Why so few leave: ", options: { bold: true } },
  { text: "$15 is still cheap, and only new members paid more.", options: { breakLine: true } },
  { text: "For PF: ", options: { bold: true } },
  { text: "Crunch and Blink are the closest rivals." },
], { x: 8.65, y: 4.04, w: 3.98, h: 1.65, fontSize: 14, valign: "top", paraSpaceAfter: 6 });

card(s8, 8.45, 5.97, 4.38, 0.78, C.accent3, C.accent4);
T(s8, [
  { text: "σ = 0.30 (SE 0.17), ", options: { bold: true } },
  { text: "significant at 10% only; first‑stage F = 15.6. Caveat: visits ≠ members." },
], { x: 8.63, y: 5.97, w: 4.02, h: 0.78, fontSize: 14, valign: "middle" });
source(s8);

s8.addNotes(
  "Finding 2: of the members PF loses to a price increase, the nested logit sends 18% to other budget chains, "
  + "mostly Crunch and Blink, 13% to premium chains, and 69% leave chain gyms entirely. A plain logit, which ignores "
  + "segments, would send only 7% to budget rivals. Diversion ratios depend on sigma and market shares, not on the "
  + "price coefficient, so this holds even though the price effect is about zero. Because sigma is uncertain, the "
  + "budget-rival share could be anywhere from 7% (sigma = 0, the plain logit) to 36% (sigma at its 95% upper bound, 0.63); "
  + "18% is our central estimate."
  + "\n\nConclusion: the hypothesis is partly supported. People do switch more within the budget segment, but most "
  + "of the few who leave stop using a chain gym. Few leave because $15 is still cheap and only new members paid "
  + "more. For PF, Crunch and Blink are the closest competitors."
  + "\n\nCaveats: sigma = 0.30 is significant only at 10% and turns negative with tighter fixed effects, so treat "
  + "the split as indicative. Sigma doesn't depend on the wrong-sign price coefficient: with price dropped it is "
  + "0.28 instead of 0.30 (partD_model/_out/d7_sigma_price_check.md). Visits are not members; we convert them with "
  + "factors from filings."
  + "\n\nBackup: full table in partD_model/_out/d3_estimates.md.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (process.env.APPLY_THEME) {
    const { applyTheme } = require(process.env.APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  const JSZip = require("jszip");
  const fs = require("fs");
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  for (const f of Object.keys(zip.files).filter((f) => /^ppt\/(slides|slideLayouts)\/[^/]+\.xml$/.test(f))) {
    const xml = await zip.file(f).async("string");
    zip.file(f, xml.replace(/name="Text 0"/g, 'name="Title 1"').replace(/name="DEFAULT"/g, 'name="Blank"'));
  }
  for (const [name, entry] of Object.entries(zip.files)) if (entry.dir) delete zip.files[name]; // entry only
  fs.writeFileSync(OUT, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
  console.log(`wrote ${OUT}`);
})();
