# Role D: draft slides 7–8 (demand model, estimates, where lost members go)

Numbers come from `partD_model/_out/d3_estimates.md` and `d4_summary.md` (Sat Dec 12). Figure:
`partD_model/_out/d4_diversion.png`. Rebuild with `d3_estimate.py` then `d4_diversion.py`.

---

## Slide 7: A demand model of gym choice

**Title (takeaway):** We model each county's adults choosing a budget gym, a premium gym, or no chain gym

**Layout:** left, a small choice tree; right, three short blocks (data, equation, instrument).

**Choice tree (draw as boxes)**

```
                 Adults in a county, each month
          ┌──────────────┼──────────────────┐
   Budget (≤ $25)     Premium (> $25)     No chain gym
   PF, Crunch, Blink,  LA Fitness, Equinox,  (no gym or an
   Edge, Retro         Life Time, NYSC,      independent)
                       Orangetheory, Anytime,
                       Gold's, Snap
```

**Bullets**
- **Market:** county (CT planning region) x month: 51 markets x 44 months, 13 chains (7,792 observations)
- **Members** = Advan visits / visits per member (calibrated to PF's and Life Time's filings); **share** = members /
  adults (ACS)
- **Model:** nested logit. σ (0 to 1) measures how much more people substitute within a segment than across it
  - Estimating equation: ln(s_j) − ln(s_0) = −α·price + σ·ln(s_j|segment) + β·ln(clubs) + fixed effects
- **Instrument:** a brand's share of its segment is endogenous (popular gyms have high shares *and* high
  unobserved quality), so we instrument it with **rival clubs in the same segment and county**
- Checked on simulated data first: 2SLS recovers the true σ; OLS overstates it

**Speaker notes:** We turn foot traffic into a demand system. Each month, adults in a county choose a budget chain,
a premium chain, or neither. The nested logit lets substitution be stronger within a segment: if Planet Fitness
gets more expensive, its members are more likely to try Crunch than Equinox. The share of a gym within its segment
is endogenous, because a gym that's popular for reasons we don't see has a high share for the same reason. We use
the number of rival clubs in the same segment as the instrument: more rivals mechanically split the segment.
Before touching the real data we simulated 200 markets with known answers; our 2SLS code recovers them, while
plain OLS overstates σ, exactly as in class.

---

## Slide 8: Estimates and where lost members go

**Title (takeaway):** Demand barely reacts to PF's price; the few who leave mostly stop using a chain gym

**Layout:** left, small table; right, `partD_model/_out/d4_diversion.png`.

**Table**

| | Nested logit, OLS | **Nested logit, 2SLS** | Price from PF's NY timing¹ |
|---|---|---|---|
| σ (substitution within segment) | 0.54 (0.06) | **0.30 (0.17)** | |
| Price effect α, per $ | wrong sign | wrong sign | ≈ 0 (0.0004, SE 0.0018) |
| First-stage F | | 15.6 | |
| Fixed effects | brand, month | brand, month | brand x month, brand x county |

¹ Only PF's NYC-area timing and state-specific price changes are left; like the event study on slide 5.

**Bullets**
- **Price sensitivity is too small to detect.** With brand-wide trends removed, α ≈ 0. The data rule out a PF price
  elasticity beyond **−0.05**: $10 → $15 costs PF at most ~1.6% of members (consistent with slide 5)
- Simpler specifications get the wrong sign: chains raised prices while their demand grew, which is why we lean
  on PF's staggered timing
- **Where lost members go (σ = 0.30):** 69% leave chain gyms, 18% go to other budget chains (Crunch 7%, Blink 4%),
  13% to premium chains. A plain logit would send only 7% to budget rivals; across the 95% range of σ (0 to 0.63)
  the budget-rival share is 7–36%
- Diversion depends on σ and shares, not on α, so it holds even though α ≈ 0

**Speaker notes:** Two results. First, price: once we remove each chain's own demand trend, the price coefficient
is essentially zero, and its confidence interval caps Planet Fitness's elasticity at about −0.05. A 50% higher
price for new members cost at most about 1.6% of members, which matches the event study. In the simpler
specifications the price coefficient even has the wrong sign, because chains raise prices when demand is growing;
that's the endogeneity problem from class, and it's why we rely on the staggered timing. Second, substitution:
σ = 0.3 means people substitute more within the budget segment than the plain logit allows, so budget rivals would
pick up 18% of PF's lost members, not 7%. Most would leave chain gyms entirely. σ is only significant at 10% and
turns negative with tighter fixed effects, so treat the split as indicative.

**Backup slide (optional):** full table `partD_model/_out/d3_estimates.md` (9 columns + robustness: market size
2x adults, no low-confidence prices, plan chains only, Black Card-weighted PF price).

---

## For slide 9 (Izzy): Role D's lines

Two separate lists: how we used AI, and the limits of the analysis (not about AI). Bold text is the slide line;
the sentence after it is for the speaker notes if the slide is short on space.

### How we used AI

Lead with the scoping line: it frames the rest (we set the question, AI helped answer it). Line 2 goes on the
slide; line 3 is for the speaker notes if space is short.

1. We scoped the problem ourselves in the project idea: how price-sensitive is budget-gym demand, and where do
   PF's lost customers go? Claude then helped specify the model to answer it: the nested logit equation, the
   rival-club instrument, the fixed effects, and how to present a price effect of about zero
2. Claude Code built the merged panel with a check after every merge, and found 62 duplicate club records in
   Advan (an old company-named and a new club-named location for the same club), which double-counted members in
   some counties
3. *(Speaker notes)* It wrote the nested logit estimator and tested it on 200 simulated datasets before it ran on
   real data; when the price coefficient came out with the wrong sign, it traced that to price rises timed with
   demand growth rather than forcing a "nice" number

### Limitations

- **We can bound the price effect, but not pin it down.** Chains raised prices while demand was growing, so most
  comparisons make higher prices look like they attract members. Only PF's own price change gives a usable answer:
  at most a 1.6% loss of members for $10 to $15, not an exact number
- **Where leavers go is less certain than how many leave.** The nest parameter (σ = 0.30) is significant only at
  10%, and it turns negative when each chain is compared only with itself within a county. The split between
  "other budget gym" (18%) and "no chain gym" (69%) is indicative; a model without nests gives 7% and 78%
- **Members are estimated from phone visits.** One visits-per-member factor per segment, calibrated on PF and
  Life Time clubs, turns visits into members. Big suburban clubs get 2-4x the visits of a typical club, so implied
  membership reaches 61-67% of adults in a few NYC suburbs (22% on average). Doubling the market size gives the
  same story (σ = 0.38)
- **Short run, two states, one price.** About two years of data after the increase, in CT and NY only. We model
  the base membership price; Black Card, joining fees and promotions are left out, and so are long-run effects such
  as rivals changing their own prices or opening clubs in response

## Notes for teammates
- **Mo (slide 3):** after removing duplicate locations the model uses **701 clubs** with full months (not 762).
  Market definition confirmed: county (CT planning region) x month.
- **Coley (slide 5):** the price result agrees with yours; the duplicate list in `partD_model/_out/d1_duplicate_clubs.csv`
  is worth one robustness rerun.
- **Elena:** slide 8 figure is `partD_model/_out/d4_diversion.png` (3400 px wide, house style).
