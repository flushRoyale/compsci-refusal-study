# Validation report (SPEC v1.0.1)

Owner: Ian. Reviewer: Jhon (BRIEF §2). **Status: draft, Python side only.** Under the independence rule (BRIEF §4), this draft was written without opening `vpp/R/`, `vpp/results/R/`, `REAL_PRICES_REPORT.md`, `report/real_prices_validation/` or `report/decisions/`. The R columns and T7 are filled in after the meeting with Jhon.

Keep failures: every failed test, discrepancy and AI mistake stays in this file with its fix (BRIEF §5).

## 1. What was validated

| | Python | R |
|---|---|---|
| Code | `vpp/python/` (scipy `linprog`, HiGHS) | `vpp/R/` (to fill) |
| Inputs | `vpp/data/clean/` real day-ahead prices; synthetic profiles `py-profiles-1`, seed 20261212 (`vpp/python/PROFILES.md`) | to fill |
| Runs | SF and NYC × Apr, Jun, Jul, Aug, Oct 2026, N = 100: base `20261213T090325Z_*`, Powerwall 3 `20261213T095505Z_*_pw3`, Q8 bound `20261213T090325Z_q8_cycling` | to fill |
| Environment | Python 3.14.6, scipy 1.18.0, numpy 2.4.6, pandas 3.0.3, pytest 9.0.3 | to fill |

Tolerance rule wherever two numbers are compared (SPEC §8): |a − b| ≤ max(abs_tol, rel_tol·|b|).

## 2. Test results

| # | Test | Python | How (Python) | R |
|---|---|---|---|---|
| T1 | Energy balance | pass | Run-time on every scenario and α in every run (11 per run), max residual ≤ 1e-6 kWh; pytest on all scenarios | |
| T2 | Battery and curtailment limits | pass | Run-time, 11 per run; pytest | |
| T3 | End of horizon | pass | Run-time, 11 per run; pytest; extra test that the end bound stops the LP from spending free starting energy | |
| T4 | Two-period benchmark | pass | pytest, three price pairs plus one hand value (`HAND_DERIVATIONS.md` §T4), incl. the no-trade case | |
| T5 | Zero storage | pass | pytest on hand instances; run-time in every run: S2 vs the closed form and S3(E = 0) vs S2, for each α (6 per run) | |
| T6 | Separable case | pass | pytest; run-time S4n = ΣS3 for each α (3 per run), rel 1e-6, abs 1e-9 | |
| T7 | Cross-language | **pending** | Script ready: `vpp/python/t7_compare.py` (§3). Waits for Jhon | |
| T8 | No look-ahead | not built in Python | R1–R3 risk layer is on the R side (README interpretation 5) | |
| T9 | Risk numbers (CVaR) | not built in Python | as T8; `cvar95` and `worst_case` are blank in Python outputs | |
| T10 | Reproducibility | pass (Dec 14, `a122295`) | `vpp/python/t10_rerun.py`: fresh clone, re-clean from raw, rerun, compare | |
| T11 | Economic curtailment | pass | pytest hand example with a negative-price hour; run-time no export when q ≤ 0, 11 per run | |
| T12 | Value accounting | pass | pytest hand example, incl. a "never" payback; run-time payment + margin = value and coordination + market access = total (9 per run) | |

**Totals.**
- pytest: 48 tests pass. These are 40 model tests and 8 tests of the T7 script.
- Run-time checks: 62/62 in each of the 20 real-price runs (10 base, 10 Powerwall 3) and in the synthetic dry run. None failed.

## 3. T7: R vs Python (pending)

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

| Pair | Rows | Passed | Largest difference | Notes |
|---|---|---|---|---|
| (fill after the run) | | | | |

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
| | T7 | (to fill) | | |

## 6. AI mistakes caught (Python side and validation)

From `report/process_log.csv`:
- **L84:** the first v1.1 draft stated Q8 as decided. It was reworded as proposed until Ian decided.
- **L89:** a test fixture error (see §5).
- **L92:** the incomplete netting in the first Q8 bound (see §5).

## 7. Known limitations (not test failures)

- **Same-hour charge and discharge (Q8, decided Dec 13, option B).**
  - The LP is kept and cycling is stated as a limitation.
  - Measured bound: $14.40 (SF Apr) and $8.03 (SF Jun) per month for 100 households, at most 3% of VPP value.
  - Negative-price hours add $0 to the VPP value: their cost is the same in S3, S4n and S4.
- **Profiles are synthetic.** The spec does not fix them (`PROFILES.md`).
- **Powerwall 3 sensitivity uses one power limit, 11.5 kW.** The datasheet's 5 kW charge limit is not modeled. This is open with Jhon.
- **Resource adequacy value is not in the model** (discussion item 1b).
