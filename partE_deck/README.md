# Role E: the team deck

**Deck:** `partE_deck/_out/final_deck.pptx`: 11 slides plus 1 backup, in Coley's style, with everyone's speaker notes.

| Slide | Content | From |
|---|---|---|
| 1 | Title and the three questions | Elena (new) |
| 2–3 | PF background, natural experiment; data and assumptions | Mo, in Coley's style (Holly's version, issue #17; same content and notes as `partA_prices/_out/A_slides_2_3.pptx`) |
| 4–5 | Event study | Coley (`partB_visits/_out/B_slides_4_5.pptx`) + footnote on slide 4 |
| 6 | Where the drop was biggest | Izzy (`partC_markets/_out/C_slides_6_9.pptx`) |
| 7–9 | Model setup; question; estimates and diversion | Holly (`partD_model/_out/D_slides_7_8_coley_style.pptx`) |
| 10 | How we used AI, limitations | Izzy, with row E filled in |
| 11 | Takeaways for a manager, next steps | Elena (new) |
| Backup | Borough-gap robustness table | Izzy |

## What changed when merging

- **Slide 4 footnote:** slide 3 counts 701 gyms (duplicate Advan listings removed); slide 4 keeps Coley's main
  sample of 760. The footnote gives the de-duplicated result (`partB_visits/_out/dedup/README.md`).
- **Slide 10, rows A–E:** Elena's AI line replaces the row E placeholder, and the row labels drop teammate names ("Prices: " not "Prices (Mo): "; #24). The speaker notes keep the names.
- **Speaker notes:** two references to "slide 8" (Holly's results) now say slide 9, because Holly's model-setup
  slide moved them back by one.
- **Formatting only:** Holly's slides use the same colors as Coley's but numbered differently in their theme, so
  their color references are renamed to keep every color the same. Izzy's titles and tags are aligned and spaced like
  the other parts. No wording on teammates' slides changed.

## Rebuild

From the repo root, with Python 3.11+ and `python-pptx` and `lxml` installed:

```bash
python partE_deck/src/e1_merge_deck.py    # team slides -> _out/merged_raw.pptx (not committed)
python partE_deck/src/e2_finish_deck.py   # + title, takeaways, footnote, row E -> _out/final_deck.pptx
```

If a teammate updates their slides, rerun both. `partE_deck/inputs/A_slides_2_3_coley_style.pptx` is a copy of
Holly's file from branch `holly-mo-coley-style`; replace it if Mo edits that version.
