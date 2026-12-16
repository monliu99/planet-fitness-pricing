# Source check for the price spells (Dec 8, 2026)

Every base, upper and promo spell in `aux/price_events.csv` (77 rows) was re-fetched and checked for its price.

| Result | Rows | How |
|---|---|---|
| Price and quote found automatically | 49 | Page text contains the `$` price and the evidence quote |
| Quote found; price shown differently | 7 | Gold's Gym prints bi-weekly prices (base_price = bi-weekly x 26 / 12); NYSC prints cents as superscript (`$ 74 99`) |
| Found in the archived page data | 10 | Crunch: price sits in the page's embedded JSON (`"base_price":21.99`) |
| Found in the archived plan API | 9 | Equinox: Wayback `id_` copy of the plans JSON (`"monthlyFee":310`, etc.) |
| Found in an archived copy | 2 | Anytime: live page is a bot-check stub; Wayback 2025-09-11 copy reads "Plans starting at $49.99" (spec uses it as the source) |

Not re-checkable here: none. Research rows not used as spells stay in `price_events.csv` as `series = reference`.
