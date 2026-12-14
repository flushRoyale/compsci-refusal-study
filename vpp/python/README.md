# Python implementation of the VPP model (SPEC v1.0.1)

Built from `vpp/SPEC.md` v1.0.1 and `vpp/data/clean/` only. Under the independence rule (`vpp/BRIEF.md` §4), `vpp/R/`, `vpp/results/R/`, `REAL_PRICES_REPORT.md`, `report/real_prices_validation/` and `report/decisions/` were not opened.

## Run

Use the Anaconda Python (scipy ≥ 1.6 with HiGHS, pandas, pytest) and run from `vpp/python/`:

```sh
/opt/anaconda3/bin/python3 -m pytest -q                       # 48 tests
/opt/anaconda3/bin/python3 run.py --synthetic --N 20           # labelled synthetic dry run (gitignored)
/opt/anaconda3/bin/python3 run.py --market SF  --months 2026-04 2026-06 2026-07 2026-08 2026-10
/opt/anaconda3/bin/python3 run.py --market NYC --months 2026-04 2026-06 2026-07 2026-08 2026-10
/opt/anaconda3/bin/python3 export_profiles.py                  # shared synthetic profiles for T7
```

Outputs go to `vpp/results/python/<UTCstamp>_<market>_<month>/`: `summary.csv`, `value.csv`, `dispatch.csv`, `tests.csv` and `run.json` (SPEC §9). One run is one market and one local calendar month.

## Layout

| File | What it does |
|---|---|
| `vpp_py/model.py` | The LP of SPEC §4–§5 as one sparse `linprog` (HiGHS) problem per block of households. `solve_independent` solves S1–S3 household by household |
| `vpp_py/scenarios.py` | S1, S2, S3, S4 and S4n (§2), with q^ind = min(α·p, p) and the S4 minimum-bid precondition (§4.9) |
| `vpp_py/checks.py` | Run-time checks T1, T2, T3 and T11 on every solution |
| `vpp_py/accounting.py` | §5.4 value accounting and the §9 summary metrics |
| `vpp_py/data.py` | Price loader and the synthetic profile generator (`PROFILES.md`) |
| `tests/` | pytest: hand-checked T4, T5, T11, T12 (`HAND_DERIVATIONS.md`), properties T1–T3, T6, input rules, profiles, the T7 script |
| `t7_compare.py` | T7: compares R and Python `total_cost` per (scenario, α) at rel 1e-6 / abs $1e-4; other columns reported as info (`vpp/VALIDATION.md` §3) |
| `program_a.py` | Program A (upfront incentive) from the published runs: break-even, split, payback, month swing; also the R-side measures and U grid (`vpp/VALIDATION.md` §3) |
| `program_a_compare.py` | Compares Program A with the R-side analysis on R's definitions |
| `t10_rerun.py` | T10: fresh clone, re-clean prices from raw, rerun everything, compare with the committed outputs (`vpp/VALIDATION.md` §4) |

## Interpretations where the spec leaves a choice (to confirm with Jhon before T7)

1. **Horizon:** one LP per local calendar month, starting at e₀ = 0.5·E with e_T ≥ e₀ at the end of the month. Annualized with 8760/T.
2. **K with λ = 0:** the peak variable is left out of the LP. The billed peak max(0, ·) is recomputed from the dispatch, and `peak_cost` = 0.
3. **`simultaneous_hours`:** fleet clock hours in which at least one household charges and discharges more than 1e-6 kWh each. Household-hours are in `run.json`.
4. **`below_min_bid_hours`** (S4 and S4n): hours in which the group's *net* export Σ(g⁻ − g⁺) is between 0 and B_min (exclusive, tolerance 1e-6). Empty for S1–S3.
5. **`cvar95` and `worst_case`:** empty. The risk layer (§6) is the R side's.
6. **`value.csv`:** α ∈ {0, 0.5, 1} × β ∈ {0, 0.25, 0.5}, S_signup = 500. S4 does not depend on α.
7. **T5 at run time:** S2 is checked against the closed form, and S3 with E = 0 against S2, for each α.
