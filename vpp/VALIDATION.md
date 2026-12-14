# Validation report (SPEC v1.0.1)

Owner: Ian. Reviewer: Jhon (BRIEF §2). **Status: T7 passed (Dec 14).** Sections 1–2 (Python column), the T7 procedure and the T7 script were written under the independence rule (BRIEF §4), before any R file was opened. R output was opened only to run T7 and the Program A cross-check, after both sides had published. R columns not observable from R's output files (R unit tests T4, T5, T12; T8–T10) are for Jhon to fill.

Keep failures: every failed test, discrepancy and AI mistake stays in this file with its fix (BRIEF §5).

## 1. What was validated

| | Python | R |
|---|---|---|
| Code | `vpp/python/` (scipy `linprog`, HiGHS) | `vpp/R/` (HiGHS via the R package `highs`) |
| Inputs | `vpp/data/clean/` real day-ahead prices; synthetic profiles `py-profiles-1`, seed 20261212 (`vpp/python/PROFILES.md`) | the same price files and the same shared profiles (`--profiles`, py-profiles-1) |
| Runs | SF and NYC × Apr, Jun, Jul, Aug, Oct 2026, N = 100: base `20261213T090325Z_*`, Powerwall 3 `20261213T095505Z_*_pw3`, Q8 bound `20261213T090325Z_q8_cycling` | 30 runs `20261214-1151…–1154…_py-profiles-1_a{0,0.5,1}_{sf,nyc}_<month>`, one α per run |
| Environment | Python 3.14.6, scipy 1.18.0, numpy 2.4.6, pandas 3.0.3, pytest 9.0.3 | R 4.4.3, highs 1.15.1 |

Tolerance rule wherever two numbers are compared (SPEC §8): |a − b| ≤ max(abs_tol, rel_tol·|b|).

## 2. Test results

| # | Test | Python | How (Python) | R |
|---|---|---|---|---|
| T1 | Energy balance | pass | Run-time on every scenario and α in every run (11 per run), max residual ≤ 1e-6 kWh; pytest on all scenarios | pass: run-time on every scenario in all 30 shared-profile runs; R's 600 run-time checks (T1–T3, T11) all pass |
| T2 | Battery and curtailment limits | pass | Run-time, 11 per run; pytest | pass (run-time) |
| T3 | End of horizon | pass | Run-time, 11 per run; pytest; extra test that the end bound stops the LP from spending free starting energy | pass (run-time) |
| T4 | Two-period benchmark | pass | pytest, three price pairs plus one hand value (`HAND_DERIVATIONS.md` §T4), incl. the no-trade case | Jhon to fill (R unit tests) |
| T5 | Zero storage | pass | pytest on hand instances; run-time in every run: S2 vs the closed form and S3(E = 0) vs S2, for each α (6 per run) | Jhon to fill (R unit tests) |
| T6 | Separable case | pass | pytest; run-time S4n = ΣS3 for each α (3 per run), rel 1e-6, abs 1e-9 | consistent: S4n = S3 exactly in all 30 R summaries (checked from output) |
| T7 | Cross-language | **pass** (Dec 14) | 110 of 110 `total_cost` rows agree; largest difference $1.1e-5 (§3) | same comparison |
| T8 | No look-ahead | not built in Python | R1–R3 risk layer is on the R side (README interpretation 5) | Jhon to fill (R risk layer) |
| T9 | Risk numbers (CVaR) | not built in Python | as T8; `cvar95` and `worst_case` are blank in Python outputs | Jhon to fill (R risk layer) |
| T10 | Reproducibility | pass (Dec 14, `a122295`) | `vpp/python/t10_rerun.py`: fresh clone, re-clean from raw, rerun, compare | Jhon to fill (R clean rerun) |
| T11 | Economic curtailment | pass | pytest hand example with a negative-price hour; run-time no export when q ≤ 0, 11 per run | pass (run-time) |
| T12 | Value accounting | pass | pytest hand example, incl. a "never" payback; run-time payment + margin = value and coordination + market access = total (9 per run) | Jhon to fill (R unit tests) |

**Totals.**
- pytest: 49 tests pass. These are 40 model tests and 9 tests of the T7 script.
- Run-time checks: 62/62 in each of the 20 real-price runs (10 base, 10 Powerwall 3) and in the synthetic dry run. None failed.

## 3. T7: R vs Python (passed Dec 14)

**Procedure, agreed before seeing any R number:**
1. Both sides run the same inputs: the same clean prices, and the shared profiles in `vpp/data/synthetic/py-profiles-1/`, if Jhon agrees (discussion item).
2. Run from `vpp/python`:
   `t7_compare.py --py-stamp <stamp> --r-root ../results/R --out ../results/t7/<date>`
   This pairs each Python run with the R folder whose name ends in `_<market>_<month>`. Use `--pair PY R` instead if the R folders are named differently.
3. **Pass/fail is on `total_cost` only.** Rows are keyed on (scenario, α), with tolerance rel 1e-6 and abs $1e-4. A row missing on either side fails.
4. Everything else is reported as information only and never fails the test. That covers `energy_cost`, `peak_cost`, `peak_kW`, export, curtailment and all `value.csv` columns. Several dispatch plans can be optimal, so these may differ legitimately.
5. Before T7 is run, confirm the seven interpretations in `vpp/python/README.md` with Jhon. A disagreement there is a spec question, not a code bug.

**The script was tested on copies of a Python run** (`tests/test_t7_compare.py`). It handles:
- R-style blanks (`NA`), other number formats and any row order;
- a 1-cent change, which fails;
- a change within tolerance, which passes;
- a missing row, which fails;
- a missing column, which gives a clear error;
- dispatch differences, which are reported as information only.

**Run (Dec 14).** R had written one folder per α, with α in `run.json` and no `alpha` column. So the script got an adapter (`--r-per-alpha`, tested in `tests/test_t7_compare.py`). It merges each market-month's three R folders into the §9 layout, writes the merged tables under the output folder, and checks that the α-independent S1 and S4 are identical across the three folders. They are (0 inconsistencies).

`t7_compare.py --py-stamp 20261213T090325Z --r-per-alpha --r-glob "*_py-profiles-1_a*" --out ../results/t7/20261214_py-profiles-1`

| Market-month | Rows | Passed | Largest difference |
|---|---|---|---|
| SF Apr | 11 | 11 | $1.6e-6 |
| SF Jun | 11 | 11 | $2.4e-6 |
| SF Jul | 11 | 11 | $4.0e-6 |
| SF Aug | 11 | 11 | $5.9e-6 |
| SF Oct | 11 | 11 | $5.7e-6 |
| NYC Apr | 11 | 11 | $8.6e-6 |
| NYC Jun | 11 | 11 | $1.1e-5 |
| NYC Jul | 11 | 11 | $1.0e-5 |
| NYC Aug | 11 | 11 | $5.5e-6 |
| NYC Oct | 11 | 11 | $5.2e-6 |
| **All** | **110** | **110** | **$1.1e-5** (max relative 1.6e-7) |

**Information-only differences:**
- **Curtailment:** two rows differ, both S4n at α = 0, in the negative-price months. SF Apr: 0.96 kWh of 39,516. SF Jun: 0.45 kWh of 39,400. The costs are equal, so these are alternative optimal plans in hours with p < 0 (the same hours as Q8). Not a discrepancy.
- **All other columns agree to within 1e-5:** energy and peak cost, peak kW, export, and every `value.csv` column, including coordination value = 0.

**Interpretations checked against R output:**
- **No. 3:** Python's `simultaneous_hours` equals R's `simultaneous_clock_hours` in all 110 rows. R's own `simultaneous_hours` column counts household-hours, which Python keeps in `run.json`. Same counts, different column names; to note in the spec.
- **No. 4:** `below_min_bid_hours` is identical in every S4 and S4n row.
- **No. 6:** R's `value.csv` holds β = 0 only, one α per folder; Python's holds the full α × β grid. The rows R has match.

**Second, independent run (Jhon + Claude Code, Dec 14, 14:57).** Run at the same time as the run above, without seeing it: the unchanged Dec 14 morning version of `t7_compare.py`, with R's three α folders merged first by a separate adapter (`vpp/analysis/t7_combine_r.py`). Result identical: 110 of 110 `total_cost` rows pass, largest difference $1.09e-05. Output: `vpp/results/t7/2026-12-14/`.

### Program A: the project's numbers and the R-side check

**Decided Dec 14:** the project uses Ian's Python Program A (`vpp/python/program_a.py`, current output `vpp/results/python/20261214T230158Z_program_A/`). The R-side analysis by Codex (`vpp/analysis/program_a/`) is the independent check. A third computation, from Ian's Python runs by a separate Codex session (`vpp/analysis/program_a_python/`), was Jhon's own verification and is not cited for results.

**Methodology, side by side.** The shared definitions are identical:
- M = the equal-weight mean of the five annualized months (β = 0);
- 10 years, U paid at the start, M received at each year-end;
- U\* = M × annuity factor, at 0, 3% and 7%;
- household share = U / U\*, aggregator margin = U\* − U.

The two sides differ only in which extra measures they report. The Python script now writes both sets, under explicit names:

| Measure | Ian's primary measure (Python) | R-side measure (also written by Python) |
|---|---|---|
| Payback | `payback_discounted_years`: fractional years to recover U from discounted receipts; "> 10" past the program | `payback_simple_years` = U / M, uncapped; `payback_discounted_whole_years` = first year-end with cumulative discounted M ≥ U, 0 at U = 0, "not within 10 years" |
| Month-to-month spread | `M_sd_sample` (n − 1) | `M_sd_population` (n), `cv_population` |
| Worst case (every year like the worst month) | margin at each discount rate (`margin_pv_worst_month`) | `worst_month_world_undiscounted` and "covers $500" |
| Upfront payments | $500 | grid {0, 250, 500, 750, 1000, 1500, 2000, 3000}, in R's long format (`program_a_grid.csv`) |
| Zero tolerance at α = 1 | 1e-6 | 1e-9 (no effect: residues are about 1e-13) |

**Comparison on R's definitions** (`vpp/python/program_a_compare.py` → `vpp/results/t7/20261214_program_A/`):
- **Grid: 144 of 144 rows pass, 864 values.** This covers M, U\*, share and margin at T7 tolerances, plus both paybacks as exact text, including 0 at U = 0 and "not within 10 years".
- **Spread and worst case: 48 of 48 values pass.** These are the min, max, mean, population SD, CV, worst- and best-month worlds and "covers $500".
- **Largest relative difference: 7.4e-6.** It is an aggregator margin of $0.47 (NYC, α = 0.5, U = $2,000) that differs by $0.000003, which is the same input difference as T7.

**For slides:**
- Name the payback convention. Simple payback is easiest to say aloud.
- The "worst month covers $500" statement holds **undiscounted**. Discounted, SF at α = 0.5 loses money in the worst case: −$16 at 3%, −$102 at 7% (`margin_pv_worst_month`).

## 4. T10: clean rerun (Python side)

`vpp/python/t10_rerun.py --workdir <empty dir>` clones the given commit. It then:
1. deletes the clean prices, the Python results and the shared profiles;
2. re-cleans the prices offline from `vpp/data/raw/` with `get_caiso.py` and `get_nyiso.py`;
3. runs the data tests and the Python tests;
4. reruns the base runs, the Powerwall 3 runs, the Q8 bound and the profile export;
5. compares everything with the committed copies.

The comparisons are:
- prices: byte for byte;
- profiles: decompressed content;
- results: every cell within rel and abs 1e-9;
- `run.json`: the test counts, battery, profile parameters, hours and cycling counts.

| Date (UTC) | Commit | Checks | Failed | Result |
|---|---|---|---|---|
| 2026-12-14 18:41 | `a122295` | 135: 10 price files, 2 pytest suites (data 9/9, Python 40/40), 103 result files, 20 profile files | 0 | **pass.** Every regenerated number is bit-identical (max difference 0). Record: `vpp/results/python/20261214T184132Z_t10/` |

To repeat before Tue 7 PM on the final commit, together with the R side's own clean rerun.

## 5. Discrepancies and fixes

| Date | Where | What was found | Fix | Caught by |
|---|---|---|---|---|
| Dec 13 | Python tests | 36/37 on the first run with the engine: the T1 fixture wrote to hour 35 of a 24-hour instance | Fixed the test fixture, not the model; 37/37, then 40/40 | the failing test (log L89) |
| Dec 13 | Python dry run | S4 refused a 5-household synthetic run (25 kW < B_min = 100 kW) | Intended behavior (§4.9 precondition); rerun with N = 20 | the precondition (L90) |
| Dec 13 | Q8 bound | The first cycling bound ignored that netting a same-hour charge and discharge can force an unpaid export | Export when q > 0, otherwise curtail more solar. About 6% of cycling household-hours still cannot be netted; there the bound is approximate (documented in `q8_cycling.py`) | own check (L92) |
| Dec 14 | T7 layout | R writes one folder per α, with no `alpha` column, unlike the §9 layout the script assumed | Adapter added to `t7_compare.py` (merge, then compare), with a test. The spec's §9 does not fix the folder layout; to note in the change log | running T7 |
| Dec 14 | Program A methodology | The two sides reported payback, spread and worst case under different conventions, so only part of the output was comparable | Python now also writes the R-side measures and the U grid; all 144 grid rows and 48 risk values match (`program_a_compare.py`) | Ian, comparing methods |
| Dec 14 | Program A | NYC α = 1 value was float residue (about 1e-13), not 0, giving a household share of 4.5e15 | Values below 1e-6 count as 0 (R used 1e-9). First output deleted | own check (L113) |

## 6. AI mistakes caught (Python side and validation)

From `report/process_log.csv`:
- **L84:** the first v1.1 draft stated Q8 as decided. It was reworded as proposed until Ian decided.
- **L89:** a test fixture error (see §5).
- **L92:** the incomplete netting in the first Q8 bound (see §5).
- **L113:** the float residue in Program A at α = 1 (see §5).

## 7. Known limitations (not test failures)

- **Same-hour charge and discharge (Q8, decided Dec 13, option B).**
  - The LP is kept and cycling is stated as a limitation.
  - Measured bound: $14.40 (SF Apr) and $8.03 (SF Jun) per month for 100 households, at most 3% of VPP value.
  - Negative-price hours add $0 to the VPP value: their cost is the same in S3, S4n and S4.
- **Profiles are synthetic.** The spec does not fix them (`PROFILES.md`).
- **Powerwall 3 sensitivity uses one power limit, 11.5 kW.** The datasheet's 5 kW charge limit is not modeled. This is open with Jhon.
- **Resource adequacy value is not in the model** (discussion item 1b).
