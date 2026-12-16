# Part C (Izzy): AI log

For slide 9 ("How we used AI"). Tool: Claude Code (Anthropic), run on Izzy's laptop. Rows marked
**Decision** were Izzy's call. Every AI output was checked as listed in the last column.

## Dec 7: first scripts, right after the planning meeting

| What Izzy asked | What the AI did | How it was checked |
|---|---|---|
| Read the latest plan; I'm Part C, what do I need to know? What's the next step? | Summarized Role C's deliverables and deadlines from `project_plan.md`; set up a local Python project and wrote the first versions of the Census download and market-build scripts | The county-shape download worked; the build script was tested on made-up data only (the real visits file didn't exist yet) |
| (same) | Tested Census downloads. The API needs a key; the bulk file it tried (2025) returned "Request Rejected", which it read as Census blocking scripts. It then tried to download the file posing as a web browser; Claude Code's safety check blocked that, and it fell back to the keyed API | Dec 9 recheck: the rejection only meant the 2025 file isn't published yet. The 2023 and 2024 bulk files work without a key, and are what we use now |
| (same) | Suggested asking Coley for club coordinates to place CT clubs in planning regions | Coley added them (plus `county_fips_pr`), but as `lat`/`lon`, not the `latitude`/`longitude` the script expected: caught Dec 9 before the script ran on real data |

## Dec 9: county market file, handover to Holly

| What Izzy asked | What the AI did | How it was checked |
|---|---|---|
| What info can I share on our shared GitHub? | Explained what is safe to commit (code, small cleaned data) and what isn't (keys, personal info, raw licensed data, files over 100 MB); scanned a copy of the repo for keys and personal data and found none | Matches the README's rule 6 (no raw data) |
| Look at the repo and my Part C folder | Read the plan, handoffs and data; flagged 4 problems in the first build script before it ran on real data: wrong coordinate column names (would have dropped every CT club), a price-file join that would crash, partial months kept, and CT county codes that wouldn't match Holly's merge | Checked against the real files' columns; Coley's `b_go_no_go.md` says Part C should use `county_fips_pr` |
| Note the important information and share an outline before building anything | Wrote the plan and the slide 6 and 9 outline first | **Decision:** Izzy approved the plan and chose written slide drafts |
| Is there another way to get Census data? | Tested live: the Census API now refuses requests without a key, but the bulk download files work without one. Rewrote the download to use them | 71 counties per year, no missing values; income spot checks (Bronx ~$49k, Manhattan ~$104k, Westchester ~$119k) |
| Build the competitor counts flexibly so the team can change the call | Put the team choices (nests, which chains count, gym types, Census year) in one settings block | **Decision:** Izzy. Tests check that each setting changes the counts as intended |
| Build the market file | Wrote `c2_build_markets.py`, 9 tests and `HANDOFF_C.md` | The first run stopped on 8 out-of-state gyms (a built-in check caught it; dropped per Coley's notes). PF clubs 187 → 207 vs. Coley's 185 → 207; every chain club-month with visits counted as open; Holly's merge code run on the real data |
| Set up GitHub | Walked Izzy through GitHub Desktop: private GitHub email on commits, commit, publish the branch, open the pull request, and a note to Holly | Izzy did each step; the AI confirmed the commit used the private email |
| Is all that info captured in git? | Listed what is in the repo and what isn't; this log and the slide draft were added as a result | — |
| Run the analysis and build the slide outline | Wrote `c3_heterogeneity.py`, importing Coley's event-study code instead of rewriting it, and split PF's price effect by market income and budget competition within each region | Reproduces Coley's slide 5 numbers exactly (an automatic check); a simulated-data test recovers planted group effects within 1.5 points |
| (same) | Found a possible dip in NYC's four big boroughs, then tested whether Blink's bankruptcy or the Black Card test explained it before reporting it: it holds without Blink and in the Jan–Jun 2024 window, but shrinks in a stricter comparison | **Decision:** present it as "a possible dip", with the cautions on the slide |
| (same) | Made the chart in Izzy's presentation standard; removed "significant" highlighting that drew the eye to the rest-of-state dots, whose gains are a pre-existing trend | Chart checked by eye against the standard's checklist |

## Dec 12: duplicates check, slides 6 and 9 in the team style

| What Izzy asked | What the AI did | How it was checked |
|---|---|---|
| Read the repo and my folder, then review Holly's Part D message: does the plan change? | Found that 27 of Holly's 62 duplicate Advan clubs sit in the four boroughs (22 NYSC), exactly where the slide 6 result is; checked that dropping them moves no market across a group cut-off; noted the team had switched to PowerPoint in Coley's style and that Holly's slide 9 lines put AI points in their own column | **Decision:** Izzy approved the updated plan |
| Execute the plan | Added a "without duplicate clubs" check to `c3` (Holly's list, with a check that our copy matches hers): the borough gap is −8.3 pts (p = 0.02) instead of −7.3 (p = 0.04), so the story holds | A new test checks the list has 62 clubs, all in Coley's visits file; the original specifications still reproduce slide 5 exactly |
| (same) | Redrew the chart in Coley's style (two panels like his slide 4, same scale in both) and built slide 6, a backup table and slide 9 as PowerPoint on an empty copy of Coley's deck, with numbers read from `c3`'s table | Exported to PDF through PowerPoint and checked every slide by eye; fixed overlaps and wrapped text over three rounds; PowerPoint file validator passed |
| (same) | Wrote "tests and teammates caught it" about the CT bug on slide 9 | Caught against this log before handover: a check against the real files' columns caught it, so the slide now says that |
| Check GitHub for anything assigned to me | Found issue #16 (Holly: fuller row D line for slide 9); saw that PR #15 was merged and that Coley's PR #19 keeps the de-duplicated sample as a robustness check, so slide 6 stays as is | Read the issue and Coley's PR on GitHub; reran the tests on the updated `main` |
| Make the #16 change | Swapped in Holly's wording and her speaker notes; the three-line row needed new spacing, and a layout check added to `c4` caught row E touching the yellow note before the slide was rendered | Rendered through PowerPoint and checked by eye |

## Lessons for slide 9
- **Fast at cross-checking teammates' files.** It read the whole repo and caught mismatches (column names, county
  codes) that are easy to miss by hand.
- **Plausible isn't the same as right.** The first build script looked fine but would have dropped every CT club
  with only a warning. Tests and checks against Coley's numbers are what made the output trustworthy.
- **Check live, don't assume, and recheck dead ends.** The Census API's no-key access had stopped; testing it
  caught that. But on Dec 7 the AI also misread an unpublished file's error as Census blocking scripts; a broader
  test on Dec 9 found the bulk files worked all along.
- **The guardrails worked.** When the AI tried to get past that error by posing as a web browser, Claude Code's
  safety check stopped it (Coley's agent hit the same kind of stop on planetfitness.com).
- **The judgment calls stayed with the team:** market definition, what counts as a competitor, slide format.
- **Reuse beats rewrite.** Importing Coley's estimator meant slide 6 can't quietly disagree with slide 5.
- **Try to break a surprising result before reporting it.** The borough dip survived two alternative explanations
  (Blink, the Black Card test) but not every check, so the slide says "possible".
