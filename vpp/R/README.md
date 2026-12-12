# VPP model in R (Jhon)

Independent R implementation of `vpp/SPEC.md`. It is built from the spec only; agents working here must not open `vpp/python/` (see `vpp/BRIEF.md` §4).

## Setup

- R 4.4 in the conda env `vpp-r` (no system R on this Mac); run everything through `conda run -n vpp-r`
- R packages: `highs` (the HiGHS LP solver), `Matrix`, `testthat`, `jsonlite`

## Run the tests (T1–T6, T11, T12; 37 tests under SPEC v1.0)

```sh
cd vpp/R
conda run -n vpp-r Rscript -e 'testthat::test_dir("tests/testthat")'
```

## Dry run on synthetic data

```sh
cd vpp/R
conda run -n vpp-r Rscript run.R --synthetic --households 100 --hours 168 --seed 42
```

Options: `--lambda 0 --alpha 0 --beta 0 --b-min 100 --signup 500` (SPEC v1.0 defaults). Outputs go to `vpp/results/R/<run_id>/` in the SPEC §9 format (`summary.csv`, `value.csv`, `dispatch.csv`, `tests.csv`, `run.json`), labelled `SYNTHETIC`. The real-price input (`--market sf/nyc --month`) is the next step.

## Files

| File | What |
|---|---|
| `R/model.R` | the LP (SPEC v1.0 §3–§5): `battery_params`, `export_prices`, `solve_group`, `solve_independent`, `run_scenario` (S1–S4, S4n), `vpp_value` (§5.4) |
| `R/checks.R` | T1–T3 and T11 checks, plus counters for simultaneous charge/discharge and below-minimum-bid hours |
| `R/synth.R` | synthetic demand, solar and test prices (labelled synthetic) |
| `tests/testthat/` | T1–T6, T11, T12, with hand-derived expected values |
| `run.R` | runs S1–S4 and S4n and writes `summary.csv`, `value.csv`, `dispatch.csv`, `tests.csv`, `run.json` |

## Notes for the spec (raised while building; all resolved in SPEC v1.0, Dec 12)

- **Export price above import price.** If q_t > p_t in any hour, the LP can buy and sell the same energy without limit, so it is unbounded. The code rejects such inputs. With negative prices and q = share × p (share < 1), q > p happens, so the [decide] on q must cover negative-price hours.
- **Peak floor.** The billed peak K is never negative (SPEC §3), so a group that exports in every hour pays no peak charge. Enforced in the code; there is no override.
- **Codex review (Dec 11).** It found one real bug (a zero-capacity battery could still cycle energy at negative prices) and several input checks to add; all fixed, with tests. Full review and actions: `vpp/reviews/2026-12-11_codex_review_R.md`.
- **λ and the feeder limit** are parameters (`lambda`, `feeder_limit`). They default to 0 and none until Ian's review. Values in tests are illustrative only.
