# Independent critique of the talk (Claude Code, Dec 14, 2026)

Reviewed: tag `talk-2026-12-15-final` (e6b2f2a = HEAD). Read-only; scratch script `.agent-scratch/claude_critique/decompose.py`. Numbers below were checked against the result files named; "my computation" marks numbers I derived from those files.

## 1. Section by section (story/index.html)

| # | Section (lines) | Verdict |
|---|---|---|
| 1 | Hero (108–111) | **Fine.** The question it asks ("research you can trust in four days?") is never answered yes/no in section 15; answer it out loud. |
| 2 | Four parts (125–131) | **Fine.** |
| 3 | The question (139–143) | **Fine.** |
| 4 | Pivot chart (151–153) | **Fix before the talk (small).** "Each step counts once" is false. `story/make_datajs.py:22` matches only `[Codex log Cn]`, but L65–L72 write `[Codex log C7; ...]`, so C7–C14 are counted twice. True total is 131 steps, not 139; the Dec 12 bar is 33, not 41. Fix the regex (`\[Codex log (C\d+)[;\]]`) and regenerate, or say "about 130". |
| 5 | The model (163–168) | **Say it out loud.** The 100 kW rule is checked against installed power only (SPEC §5.2, l. 99). In 50–97 hours per month the fleet exports below 100 kW and is still paid (`below_min_bid_hours`, S4, R summaries). The LP also plans each month **with hindsight** (paper l. 56). The page never says either. |
| 6 | Two markets (176–179) | **Fine.** 126 negative hours in SF and 0 in NYC, 40 vs 3 hours above 20¢, maxima $0.26 (Oct 5, 6 PM) and $0.85 (Jul 3, 6 PM). I rechecked these against `vpp/data/clean`. |
| 7 | Average day (188–190) | **Fix the headline or say it.** "Cheap at midday" holds for SF only. NYC's cheapest hour is 3 AM ($0.036 against $0.047 at noon, `data.js` price). Suggested: "In San Francisco power is cheapest at midday; everywhere it is dearest in the evening." |
| 8 | Results (200–202) | **Fix before the talk (wording).** The $125/$81/$0 and $306/$200/$0 figures are correct (R; Python within $0.000002). But the big headline states the numbers with no condition. Both apply to homes that do not exist in reality: CA homes get net billing above wholesale (section 12), and NYC batteries are ineligible. Put the condition in the headline: "If a home earns nothing for exports alone, pooling is worth about $125 a year in SF ($306 at New York prices)." |
| 9 | Market access (214–220) | **Say it out loud.** The text is honest ("holds by design"). Know the stronger fact: S4 equals S3 at α = 1 exactly in all 10 months (my computation). Pooling is therefore just the wholesale export price. A home with solar and no battery would gain about $157/yr in SF and $300 in NYC from the same access, against $125/$306 for a battery home (my computation, R summaries). The value is export-tariff value, not battery value. |
| 10 | Reserve (228–230) | **Fine, with one caveat.** $9.49→$13.17, $47.33→$46.25, $93.86→$80.89 and $30.88→$26.80 match `risk_py-profiles-1_*/summary.csv` (23 and 24 days). "Buys little protection" holds at multiplier 1 only: at spike multipliers 2–10, SF's worst day improves from $46.88 to $41.02. Reserve's real purpose, outage backup, is not valued (the paper says so; the page does not). |
| 11 | Program A (243–255) | **Say it out loud.** 40%/16%, 4.0/1.6 years, $787/$1,126 and $1,070/$2,613 are correct; the 7% worst-case claim also holds ($553/$791). Three caveats: (a) "the most an aggregator could pay and still break even" holds only at 0% discount and **zero program costs** (the paper says "before other program costs"; the page drops it); (b) at 3% the $500 is 47% of value, not 40%; (c) the Sunrun/Ava program is East Bay, closed to new enrollment, and its homes keep net-metering credits on top (SOURCES_CHECK row 30). Callout: ELRP A.4 events are 1–3 h, not "3-hour", and need ≥500 kW aggregated (row 35). |
| 12 | Caveat (264–278) | **Fine factually** (credit above price in 90% of hours, 5.9× at 4–8 PM, row 42), but too dense to read aloud. **Fix or say:** the "leaves out" list names only an *understating* omission (capacity). Add hindsight dispatch, wholesale-priced imports, the unenforced hourly 100 kW and no aggregator or battery-wear costs. |
| 13 | Two models (287–289) | **Say it out loud.** 110/110 and "without looking at the R code" are confirmed (VALIDATION l. 3, §3). But both sides used Claude Code, the same AI-drafted spec and the same households. T7 proves implementation fidelity, not that the model is right (the net-billing gap was in the spec). |
| 14 | People caught (298–310) | **Say it out loud / reword.** The headline says "People caught the errors", but the figure "22 rows where an AI mistake was caught" is mostly AI catching AI (e.g. L36, L41, L58, L59, L77, L80, L99, L105). Two of the five list items were also caught by tools. Say: "22 logged; most caught by the tools; the two that changed the answer were Ian's." |
| 15 | The answer (318–319) | **Fine** (no unmeasured cost claim). "Reran everything exactly" is supported by T10 on both sides (VALIDATION §4, L128). |

Checker note: `check_story.py` misses $787/$1,126/$1,070/$2,613, which are correct and set from `data.js`. It "matches" 40%, 16%, 110 and 3% only by coincidence (to a reserve fraction, a daily price, a daily revenue and hourly prices). Do not claim an automated check of every number; I checked these by hand.

## 2. Consistency across pages

- **Headline numbers, T7 110/110, Program A 40%/16%, NYC as a price comparison:** consistent on the story page, start page, README and paper.
- **California caveat:** consistent; wording differs ("averaged above" in the paper, "most hours" in the story) but both fit SOURCES_CHECK row 42.
- **Small mismatches, not for the talk:** README says D1–D28 (the others say 29). Part 1 is "Dec 1–5" in the README and start page but "Dec 2–5" in the story. The start page says Program A was "computed three ways"; VALIDATION l. 89 does not cite the third.
- **Hindsight:** the paper discloses it (l. 56); the story does not.

## 3. Five hard questions, 20-second answers

1. **"Your question is about the cost of research. What did AI save?"** "We did not measure it; we have no no-AI counterfactual and no active-hours data. What we can show is speed and where the errors were caught. We went from a pivot to two cross-checked models in about three and a half days, and the errors that changed the answer were caught by a person."
2. **"Isn't your $125 just the value of an export price, not of batteries or pooling?"** "Yes, in this model. A pooled home with full wholesale access costs exactly what a lone home at the full wholesale price costs. Pooling is the ticket over the 100 kW minimum. By our calculation, a solar-only home would gain about as much from the same access."
3. **"Who is this number for? California homes get net billing and New York won't admit 5 kW batteries."** "It is a benchmark of the market-access channel against a zero-export alternative, not a household's bill. The value falls to zero as the home's own export price reaches wholesale. In California a VPP has to earn on top of net billing through grid-event payments; that is our v1.1, next work."
4. **"Two models agree, but same spec, same data, same AI assistant. What does T7 prove?"** "That the code does what the spec says, to a hundred-thousandth of a dollar. It cannot catch a wrong spec. The net-billing error was in the spec, and only domain knowledge found it."
5. **"Five months with hindsight, no battery wear, no aggregator costs. Is $125 an upper bound? Is a 4-year payback real?"** "The levels are optimistic: hindsight dispatch, three summer months and no winter. The payback ignores operating costs and discounting. Read the numbers as a ceiling under stated assumptions. The reserve test uses last week's prices instead of hindsight."

## 4. Presentation risks

- **Time:** 15 sections in 8 minutes is about 30 s each. Sections 11 and 12 each need 60 s or more if read; do not read paragraphs, speak the headline plus one number.
- **Hover:** the tooltips do not work on a projector. The range and price charts have only axis labels, so say the key number.
- **Logistics:** fonts load from Google; the system fallback is fine offline. Open `story/?present`, test ↓ on the venue machine, and agree who speaks which section.
- **5-minute version:** cut 2 (parts), 4 (pivot chart), 7 (average day) and 10 (reserve: one sentence while scrolling). Merge 8 and 9. Keep the 12 headline only.

## 5. Compared with the Codex critique

*(Added after writing sections 1–4.)* Codex reviewed the earlier tag `talk-2026-12-15` (1ca3d3f), and most of its "fix" items are already fixed in e6b2f2a ("by design", "worst observed day", NYC as a comparison, no claim about AI cost).

- **What it missed:**
  - the double count of C7–C14. Its "136 deduplicated rows" uses the same faulty regex.
  - NYC's cheapest hour is at night, not midday.
  - The solar-only comparison: wholesale export access is worth as much without a battery.
  - "People caught" sits next to a count that is mostly AI catching AI.
  - The reserve helps SF's worst day at spike multipliers 2–10.
  - The Sunrun/ELRP terms: East Bay, closed, keeps net metering; 500 kW minimum, 1–3 h events.
- **What it found that I did not:** dropping July lowers NYC's mean from $306 to $230. Worth knowing for question 5. It also reran both test suites.
- **Disagreement:** it calls the market-access claim "fix before the talk"; on the current page ("holds by design") I rate it fine. It also flags "solar glut" as an unproven cause; that is standard and fine to say.
