# VPP model in R (Jhon)

Independent R implementation of `vpp/SPEC.md`. It is built from the spec only; agents working here must not open `vpp/python/` (see `vpp/BRIEF.md` §4).

## Setup

- R 4.4 in the conda env `vpp-r` (no system R on this Mac); run everything through `conda run -n vpp-r`
- R packages: `highs` (the HiGHS LP solver), `Matrix`, `testthat`, `jsonlite`

## Run the tests (T1–T6)

```sh
cd vpp/R
conda run -n vpp-r Rscript -e 'testthat::test_dir("tests/testthat")'
```

## Dry run on synthetic data

```sh
cd vpp/R
conda run -n vpp-r Rscript run.R --synthetic --households 100 --hours 168 --seed 42
```

Outputs go to `vpp/results/R/<run_id>/` in the SPEC §9 format, labelled `SYNTHETIC`. Real NYISO prices come after the data pipeline exists and the spec is frozen.

## Files

| File | What |
|---|---|
| `R/model.R` | the LP (SPEC §3–§5): `battery_params`, `solve_group`, `run_scenario` |
| `R/checks.R` | T1–T3 checks, plus simultaneous charge/discharge counter |
| `R/synth.R` | synthetic demand, solar and test prices (labelled synthetic) |
| `tests/testthat/` | T1–T6, written before the code, with hand-derived expected values |
| `run.R` | runs S1–S4 and writes `summary.csv`, `dispatch.csv`, `tests.csv`, `run.json` |

## Notes for the spec (raised while building)

- **Export price above import price.** If q_t > p_t in any hour, the LP can buy and sell the same energy without limit, so it is unbounded. The code rejects such inputs. With negative prices and q = share × p (share < 1), q > p happens, so the [decide] on q must cover negative-price hours.
- **Peak floor.** The billed peak K is never negative (SPEC §3), so a group that exports in every hour pays no peak charge. Enforced in the code; there is no override.
- **Codex review (Dec 11).** It found one real bug (a zero-capacity battery could still cycle energy at negative prices) and several input checks to add; all fixed, with tests. Full review and actions: `vpp/reviews/2026-12-11_codex_review_R.md`.
- **λ and the feeder limit** are parameters (`lambda`, `feeder_limit`). They default to 0 and none until Ian's review. Values in tests are illustrative only.
