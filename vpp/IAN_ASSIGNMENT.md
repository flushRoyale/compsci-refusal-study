# Ian's technical assignment: VPP model in Python (updated Dec 12, 2026: handoff, you lead from here)

Hi Ian. This is your part of Part 2, written so you can start without reading the whole chat history. It is a proposal: change anything that doesn't fit, and tell Jhon.

**You are the technical and validation lead:** the energy assumptions, the Python model, and checking that the results are right.

## The project in 30 seconds

- **Overarching question:** how does AI change the cost of producing reliable economic research, and what human capital remains necessary?
- **Our applied case:** when does grouping household solar and batteries into a virtual power plant (VPP) create economic value, and does it hold up when prices spike?
- **How we check it:** the model is built twice, independently. You build it in Python; Jhon builds it in R. We compare the two and test both against hand-solved benchmarks. Agreement only counts if the two were built separately.
- **The process is evidence too.** We log time, tries, AI mistakes and fixes.

Read next: `vpp/SPEC.md` (the shared math, about 2 pages) and `vpp/BRIEF.md` §4 (independence rule) and §8 (logging).

## Dec 12 handoff: you lead from here

From Sat evening Jhon steps back to rehearse his part of the talk. **The remaining project work is yours**, including two decisions we were going to make together. Everything Jhon's side built is pushed and checked: the frozen spec (v1.0.1), the R model on the real SF and NYC prices (built twice by two AI agents with identical results, then rerun exactly), the export-credit and reserve runs, the deck structure (`report/deck_structure.html`) and the draft deck (`deck/index.html`).

**Your list, in this order**

| # | What | Where | Notes |
|---|---|---|---|
| 1 | Python model from the spec, with your own tests (T1–T6, T11, T12) | `vpp/python/` | **Do not open the R results until yours exist** (list under Task 2 below). |
| 2 | R vs Python comparison (T7) and the validation write-up | `vpp/VALIDATION.md` | Only now open `vpp/results/R/` and `REAL_PRICES_REPORT.md`. |
| 3 | **Decide Q8, negative prices.** At negative prices the R model buys far more than the houses need and burns it in battery losses (charging and discharging in the same hour). | write the decision in the `vpp/SPEC.md` change log | Jhon's suggestion: keep the model and state it as a limitation (no time to test a one-mode battery). Your call. |
| 4 | **Decide Q10, α for the headline**: what a household earns for exports on its own. | same | Jhon's suggestion: show the range α = 0 / 0.5 / 1 rather than one number. Your call. |
| 5 | Your slides in the deck: 4 and 5 (the model and the energy assumptions) and 10 (validation, limits, where real VPPs differ) | `deck/index.html` | Each slide's notes (press P) give its message, time and evidence. |
| 6 | Fill result slides 8 and 9 **after T7**, from the CSV files they name, and check every number against its file | `deck/index.html` | Jhon rehearses these slides from `report/real_prices_validation/jhon_speaker_notes.md`, so keep his wording in sync. |
| 7 | Sources: read the CAISO and NYISO rules cited in `vpp/ASSUMPTIONS_REVIEW.md`; find a source for the $500 sign-up payment or drop the number | slides 5, B2, B3 | |
| 8 | Before Tue 7 PM: clean rerun from raw data (T10) and a final number check | | |

**Dropped** (no time): the productivity chart (slide 11 shows the six caught mistakes only), the one-mode battery sensitivity, CVaR, and the demand and solar shocks.

**Still needed from you:** your schedule until Tuesday, so that you and Jhon can fit in one joint rehearsal.

**Git:** you commit and push your own work. Your AI agent follows `AGENTS.md`: git is read-only for it unless you say yes (`project/PARALLEL_BUILDS.md` §1).

## Your tasks

### Task 1: review the spec (Fri Dec 11 → Sat morning) ✅ done Dec 12

**Done.** Your answers of Dec 12 are in the spec's change log (v1.0 entry): value created vs value shared with households, economic curtailment at negative prices, market access through the minimum bid as the main reason to group houses (new diagnostic scenario S4n), battery defaults kept as the conservative low end, all five months. Two numbers still need a public source before they go on a slide: B_min = 100 kW (CAISO) and the $500 sign-up payment. The original questions are kept below for the record.

The [decide] items in `vpp/SPEC.md` need your energy-economics judgment. For each one, write your choice and a one-line reason in the spec's change log:

1. **Export price q:** is it realistic to sell exported energy at the wholesale price, or only a fraction of it?
2. **Why aggregation creates value:** pick 1–2 mechanisms from SPEC §5:
   - (a) aggregate peak charge λ
   - (b) feeder limit F
   - (c) minimum market size
   - (d) diversity of household peaks

   Suggest a value or a range, and say where real VPPs differ from our model.
3. **Study months:** San Francisco is the primary market (CAISO) and NYC the comparison (NYISO). Five matched 2026 months are already downloaded (`vpp/data/CANDIDATES.md`). Pick the baseline and highlighted months. San Francisco has negative-price hours in April and June, so also say how exports should be paid when prices are negative.
4. **Battery defaults:** 10 kWh, 5 kW, 95% / 95% efficiency, 20% reserve. Keep or change them.
5. **Cross-language tolerance** for comparing the Python and R results.

Use only public information and your general knowledge. **Do not use confidential documents or data from any employer or its customers.**

**Done when:** every [decide] item has an answer, and Jhon agrees to freeze `SPEC.md` as v1.0.

### Task 2: Python engine (Sat Dec 12)

Build the model in `vpp/python/` from `SPEC.md` only.

- Scenarios S1–S4 and S4n as linear programs (SPEC v1.0 §2). Suggested tools: `cvxpy` or `scipy.optimize.linprog` (HiGHS), plus `pandas` and `pytest`.
- Write the tests first, with the expected values worked out by hand from the spec: T1–T6, T11 and T12 in SPEC §8. T4 is the two-period benchmark and T11 has a negative-price example; do them on paper first.
- Inputs: small synthetic data first, then the cleaned San Francisco prices (and NYC for comparison) from `vpp/data/clean/`.
- Outputs in the format of SPEC §9, under `vpp/results/python/<run_id>/`.
- **Independence:** do not open `vpp/R/`, `vpp/results/R/`, `REAL_PRICES_REPORT.md`, `report/real_prices_validation/` and `report/decisions/` until your Python results exist, and tell your AI agent the same. The R model already has results on real prices (since Dec 12); if you see them before your own, our cross-check (T7) loses its value. Everything you need is in `vpp/SPEC.md` (now v1.0.1) and `vpp/data/clean/`. If the spec is unclear, ask Jhon and record the answer in the spec's change log.

**Done when:** T1–T6, T11 and T12 pass, and S1–S4 and S4n run on synthetic data and on one month of real prices.

### Task 3: validation (Sun Dec 13)

- Run the comparison with the R results: T7. Investigate every discrepancy and find which side is wrong, or whether the spec was ambiguous.
- Check T8 (no look-ahead) on Jhon's risk strategies.
- Write `vpp/VALIDATION.md`: each test, pass or fail, every discrepancy found and how it was fixed, and any AI mistake your tests caught.

**Done when:** T1–T9 pass on both sides, or every failure is explained in `VALIDATION.md`.

### Task 4: results and talk (Mon Dec 14 – Tue Dec 15)

- Charts for S1–S4 and S4n: total cost, the group's peak, and the value of the VPP split into coordination (S3 vs S4n) and market access (S4n vs S4), next to what households are actually paid (SPEC §5.4).
- Your two presentation blocks, about 1 min 20 s each: "VPP economics and the optimization model" and "Independent validation and results".
- A short note on where our model differs from real commercial VPPs. This is your energy expertise; it is one of the strongest parts of the defense.

## Working with AI agents

Let the agent write the code. Your job is to specify, test and understand it.

Here is a starting prompt you can paste into Claude Code or Codex, run inside `vpp/python/`:

> Read `../BRIEF.md` (sections 4, 7, 8) and `../SPEC.md`. Do not open or search `../R/`, `../results/R/`, `../../REAL_PRICES_REPORT.md`, `../../report/real_prices_validation/` or `../../report/decisions/`. Implement scenarios S1–S4 and S4n from SPEC §2–§5 as linear programs in Python. Write the pytest tests for T1–T6, T11 and T12 from SPEC §8 first, with expected values derived from the spec, and show me the hand derivation for T4 before coding. Then implement until the tests pass. Write outputs in the SPEC §9 format. If anything in the spec is ambiguous, stop and ask me instead of guessing. Never invent data.

## Logging (5 seconds per task)

After each task, add one row to `report/process_log.csv` (format in `vpp/BRIEF.md` §8):

- start time
- what you did
- which tool you used
- number of tries
- what you fixed by hand
- whether an AI mistake was caught

Leave a time blank if you didn't note it; don't guess it later. If you can, note active minutes (time you actually spent working, not time the agent was running).

## Hand-off points with Jhon

| When | You give | You get |
|---|---|---|
| Sat morning ✅ | answers to the [decide] items | frozen `SPEC.md` v1.0 (done Dec 12) |
| Sat evening | Python passes T1–T6, T11, T12 | nothing: San Francisco and NYC prices are already in `data/clean/` |
| Sun | Python results for S1–S4 and S4n | R results for the comparison |
| Mon | charts + `VALIDATION.md` | draft slides to review |

## Open questions for you

- Your available hours each day until Tue. A rough number is fine.
- Fork or collaborator access to the repo: which is easier for you?
- Which AI tools you'll use: Claude Code, Codex, or both.
