# Role C: slides 6 and 9 (where the effect differed; how we used AI and limitations)

**Status (Sat Dec 12):** built as PowerPoint in the team style (Coley's deck):
`partC_markets/_out/C_slides_6_9.pptx` = slide 6, a backup table for slide 6, and slide 9, with speaker notes.
Rebuild with `c3_heterogeneity.py` then `c4_slides.py` (see `HANDOFF_C.md`); the numbers on the slides are read
from `c3`'s table. Open items are at the bottom. Charts and tables to Elena by **Sun Dec 13, 9pm**; final slides by
**Mon Dec 14, noon**. Dry run Mon Dec 14, 7pm; presentation Tue Dec 15, 10:05am.

---

## Slide 6: Did the price rise hit harder in poorer or more crowded markets?

- **Hypothesis card:** If price-sensitive members left, PF should have lost the most ground **where incomes are
  lower or cheap rivals are close by**.
- **Finding:** No income gap; PF slipped only where budget rivals are densest.
- **Chart** (`c3_heterogeneity.png`): two panels like Coley's slide 4 (NYC metro | rest of CT + NY). PF's change
  in visits vs. competitor gyms for lower/higher-income and fewer/more-budget-rival markets, 95% ranges clustered
  by market, with each pair's gap in its header.
- **Stat cards:** **−7.3 pts**, PF in NYC's 4 big boroughs vs. its suburbs (p = 0.04). **4**, markets behind that
  gap: a signal, not proof.
- **Conclusion:** Income: not supported (lower- and higher-income markets moved alike). Competition: weak support
  (PF lost ground only where Blink and Crunch are a short trip away).
- **Robustness note:** holds without duplicate clubs (−8.3 pts) or Blink (−7.3 pts); weaker vs. gyms in similar
  markets (p = 0.17).

**Speaker notes (in the file):** Coley showed the price rise didn't cost PF traffic overall; we asked whether that
held everywhere. PF clubs split at the median within each region by county income and by budget rival clubs
(Blink, Crunch, Edge, Retro) in Nov 2023, slide 5's model run for each group. Income made no difference (p ≥ 0.24
in every version). In the four boroughs (16–27 budget rivals per county), PF slipped −4.5% vs. competitors while
the NYC suburbs rose +3.1%. At $14.99, PF's edge over Blink and Crunch shrank from ~$12 to ~$7 a month. Fits
slide 8: the few leavers who switch go mostly to Crunch and Blink. Cautions: 4 markets; vs. gyms in the same kind
of market the gap shrinks to −5.7 pts (p = 0.17); outside the NYC area compare the two groups, not zero (PF was
already out-growing competitors there).

## Backup slide: The borough gap holds in most checks, but rests on 4 markets

NYC area, "more budget rivals" (the 4 boroughs) minus "fewer" (NYC suburbs):

| Check | More rivals | Fewer rivals | Gap (95% range) | p |
|---|---|---|---|---|
| **Main (slide 6): SEs clustered by market** | −4.5% | +3.1% | −7.3 pts (−13.8 to −0.4) | 0.04 |
| SEs clustered by club, as on slide 5 | −4.5% | +3.1% | −7.3 pts (−13.4 to −0.9) | 0.03 |
| Without the 62 duplicate clubs Holly found | −4.6% | +4.1% | −8.3 pts (−14.4 to −1.7) | 0.02 |
| Without Blink in the comparison | −4.6% | +2.9% | −7.3 pts (−13.8 to −0.4) | 0.04 |
| NYC test window only (Jan–Jun 2024) | −6.0% | +0.5% | −6.5 pts (−11.0 to −1.8) | 0.01 |
| PF vs. gyms in the same group each month | −2.5% | +3.4% | −5.7 pts (−13.4 to +2.7) | 0.17 |
| Gyms of any kind instead of budget rivals* | +1.9% | −2.4% | +4.4 pts (−3.3 to +12.7) | 0.27 |

\* Different groups: counting every gym puts Manhattan, Nassau, Suffolk, Westchester and western CT in "more", and
moves the Bronx, Brooklyn and Queens to "fewer". No gap there, so it's cheap rivals specifically that matter.
Income never mattered: the income gap has p ≥ 0.24 in every check, in both regions.

Without the duplicates, the other checks also hold: without Blink −8.3 pts (p = 0.02), test window −7.7 pts
(p < 0.01), same-group comparison −6.1 pts (p = 0.13). No market changes group when they're dropped.

---

## Slide 9: How did we use AI, and what can't our data tell us?

Organized as Holly suggested: AI points in one column, limitations of the analysis (not the AI) in the other.

- **Our rule (top card):** We scoped the questions; AI helped specify the methods and write the code. **Every
  result was checked by a test, simulated data or a teammate.**
- **How we used AI**
  - A, Prices (Mo): Claude Code built the price file; an Antigravity reviewer checked every plan and change
    *(from Mo's AI log)*
  - B, Visits (Coley): an AI agent ran the Advan pull on Yale's cluster; the event study was checked against
    pyfixest *(from Coley's handoff; confirm with Coley)*
  - C, Markets (Izzy): Claude Code built the county file and slide 6 on slide 5's code, so the numbers match
  - D, Model (Holly): Claude helped specify the nested logit and its instrument, tested it on 200 simulated
    datasets, and explained the wrong-sign price effect *(Holly's wording, issue #16; her longer version is in the
    speaker notes)*
  - E, Deck (Elena): **[placeholder: ask Elena]**
  - Yellow note: AI was wrong with confidence: our first script would have silently dropped every CT club. A check
    against the real files caught it.
- **Limitations**
  1. We can bound the price effect, not pin it down: only PF's own timing gives a usable answer
  2. Visits aren't members or revenue, and only new members paid more; existing members kept $10
  3. Where leavers go is indicative: σ is significant only at 10%; budget rivals get 7–36% of leavers
  4. Few markets for the differences: the borough result rests on 4 counties; income is a 5-year average
  5. Short run, two states, base price: about two years in CT + NY; Black Card, fees and promos left out

Longer versions of each line (Holly's four limitations, Mo's full AI line) are in the speaker notes and in each
part's AI log.

---

## Open items
- [x] **Coley:** the de-duplicated sample is a robustness check only (PR #19), so slide 6 keeps its main result.
- [ ] **Coley:** confirm his slide 9 line (row B).
- [ ] **Elena:** one line on how AI helped with the deck (row E), and the final call on Coley's style.
- [ ] **Team:** OK with slide 6's design (median split within each region, Nov 2023 groups, SEs clustered by
  market)?
- [x] Holly's PR is on `main`; our copy of her duplicate list matches hers (checked by `c3` and its test).
- [x] Row D replaced with Holly's line (issue #16).
- [x] Maps: skipped (the result rests on 4 markets; listed under next steps)
