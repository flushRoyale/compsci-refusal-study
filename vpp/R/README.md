# VPP model in R (Jhon)

Independent R implementation of `vpp/SPEC.md`. It is built from the spec only; agents working here must not open `vpp/python/` (see `vpp/BRIEF.md` §4).

## Setup

- R 4.4 in the conda env `vpp-r` (no system R on this Mac); run everything through `conda run -n vpp-r`
- R packages: `highs` (the HiGHS LP solver), `Matrix`, `testthat`, `jsonlite`, and `digest` (input and source SHA-256).

## Run the tests

```sh
cd vpp/R
conda run -n vpp-r Rscript -e 'testthat::test_dir("tests/testthat")'
```

## Dry run on synthetic data

```sh
cd vpp/R
conda run -n vpp-r Rscript run.R --synthetic --households 100 --hours 168 --seed 42
```

The dry run uses generated prices and writes the original synthetic CSVs.

## Day-ahead prices

From the repository root, run one city-month, all study months for one city, or both cities across every study month.

```sh
/opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla vpp/R/run.R --market sf --month 2026-04
/opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla vpp/R/run.R --market nyc --month all
/opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla vpp/R/run.R --month all
```

The runner reads the local April, June, July, August and October 2026 CSVs in `vpp/data/clean/`. It checks the zone, signed prices, unit conversion, order and exact coverage between consecutive local month boundaries. Demand follows the local clock, and solar uses one cloud draw per local date. Every run restarts from the same seed, so equal-length study months use the same synthetic household profiles.

| Option | Default | Meaning |
|---|---:|---|
| `--households`, `--seed` | 100, 42 | Households and profile seed |
| `--profiles` | none | Folder in `vpp/data/synthetic/` with shared demand and solar files (`SF_<month>.csv.gz`, `NYC_<month>.csv.gz`). Replaces the R generator and `--seed`; used for T7 (decision Dec 14: `py-profiles-1`). Folder name gets `<profiles>_a<alpha>_` before the market-month |
| `--e`, `--p` | 10, 5 | Battery capacity (kWh) and power (kW) per household |
| `--eta-c`, `--eta-d` | 0.95, 0.95 | Charge and discharge efficiencies |
| `--reserve`, `--e0` | 0.2, half of E | Reserve fraction and initial energy (kWh) |
| `--lambda`, `--alpha`, `--beta` | 0, 0, 0 | Peak charge, individual export share and household value share |
| `--b-min`, `--signup` | 100, 500 | Minimum bid (kW) and one-time sign-up payment ($) |
| `--hours` | 168 | Synthetic run length. Real runs always cover a whole local month. |

Each invocation writes a fresh folder under `vpp/results/R/` for each run. The real-price folder name includes the market and month. The CSVs and manifest carry the label “real prices (CAISO SLAP_PGSF-APND / NYISO N.Y.C.), synthetic demand and solar”.

- `summary.csv` reports monthly wholesale costs and dispatch measures for each scenario. The existing `simultaneous_hours` counts **household-hours** with simultaneous charging and discharging. The added `simultaneous_clock_hours` counts distinct hours in which any battery does both. `below_min_bid_hours` counts fleet hours with positive net exports below the model's bid threshold.
- `value.csv` reports the monthly group value and its decomposition, the sample annualized per household, and the household/aggregator split.
- `dispatch.csv` includes sampled households, the original UTC interval start and input price, and the corresponding local date and clock hour.
- `tests.csv` records T1, T2, T3 and T11 on every scenario. A failed real-run check gives a nonzero exit status and leaves its diagnostic files on disk.
- `run.json` identifies the actual market, zone, source path relative to the repository root, byte-level SHA-256, signed price range ($/kWh), negative-price count, parameters, seed, versions, Git base commit and hashes of the R code used. Real-run wall time starts at price loading and ends after the CSV writes, immediately before the manifest is written.

## Files

| File | What |
|---|---|
| `R/model.R` | the LP (SPEC v1.0 §3–§5): `battery_params`, `export_prices`, `solve_group`, `solve_independent`, `run_scenario` (S1–S4, S4n), `vpp_value` (§5.4) |
| `R/checks.R` | T1–T3 and T11 checks, plus counters for simultaneous charge/discharge and below-minimum-bid hours |
| `R/synth.R` | synthetic demand, solar and dry-run prices |
| `R/prices.R` | market mapping, calendar and unit validation, local clock and price provenance |
| `tests/testthat/` | T1–T6, T11, T12, price and time-zone fixtures, and CLI repeatability |
| `run.R` | runs S1–S4 and S4n and writes `summary.csv`, `value.csv`, `dispatch.csv`, `tests.csv`, `run.json` |

## Notes for the spec (raised while building; all resolved in SPEC v1.0, Dec 12)

- **Export price above import price.** If q_t > p_t in any hour, the LP can buy and sell the same energy without limit, so it is unbounded. The code rejects such inputs. With negative prices and q = share × p (share < 1), q > p happens, so the [decide] on q must cover negative-price hours.
- **Peak floor.** The billed peak K is never negative (SPEC §3), so a group that exports in every hour pays no peak charge. Enforced in the code; there is no override.
- **Codex review (Dec 11).** It found one real bug (a zero-capacity battery could still cycle energy at negative prices) and several input checks to add; all fixed, with tests. Full review and actions: `vpp/reviews/2026-12-11_codex_review_R.md`.
- **λ and the feeder limit** are parameters (`lambda`, `feeder_limit`). They default to 0 and none until Ian's review. Values in tests are illustrative only.
