# Real SF/NYC prices in the R model: Claude Code's version

Claude Code (Opus 5.5), Dec 12 2026, 15:26–15:34 PST, worktree `prices-claude` (from `abc7e62`). Built from the shared brief, without looking at Codex's worktree. Nothing committed.

Every number below comes from files in `vpp/results/R/` (the run index is `20261212-153234_real_prices_index.csv`).

## What changed

| File | Change |
|---|---|
| `vpp/R/R/prices.R` (new) | Price loader. Reads `vpp/data/clean/<month>_<zone>.csv` and stops with a clear message on a missing column, wrong zone, unreadable or off-the-hour timestamp, non-finite price, $/kWh ≠ $/MWh / 1000, duplicate hour, hours out of order, an hour outside the local month, or a missing hour. The expected hours are every UTC hour from local midnight on day 1 to local midnight on day 1 of the next month, so a clock change gives 23 or 25 hours. Maps each hour to the local clock (Pacific for SF, Eastern for NYC). Negative prices are kept as they are. Records the SHA-256 of the file, hours, negative-price hours and min/max/mean price. `real_inputs()` builds demand and solar aligned to local time. |
| `vpp/R/R/synth.R` | `synthetic_demand()` and `synthetic_solar()` take an optional local hour (and local day for the cloud factor). Without them they behave exactly as before (tested with `identical`). |
| `vpp/R/run.R` | New `--market sf\|nyc\|all` and `--month YYYY-MM\|all` options, plus `--capacity` and `--power` for the larger-battery check. One function writes the five SPEC §9 files for synthetic and real runs alike. Real runs add UTC and local time to `dispatch.csv`; `run.json` has the full price provenance, wall time per scenario, the git commit and an `uncommitted_changes` flag. `--month all` writes an index CSV. `--synthetic` gives the same numbers as before (checked: S4 = −744.85640 for the default run, as on Dec 12 at 15:20). |
| `vpp/R/tests/testthat/test-prices.R` (new) | 16 tests, written before the loader (fixtures are hand-built CSVs with hand-worked expected values). |
| `vpp/R/README.md` | How to run real prices; file map. |
| `report/process_log.csv` | Row L58. |

## Tests

- **53/53 pass** (120 expectations): the 37 existing tests are unchanged and pass, plus 16 new ones:
  - the loader accepts a correct file and keeps negative prices;
  - it rejects each of: a missing hour, a duplicate hour, an hour outside the month, unsorted hours, an NA price, text in place of a price, the wrong zone, a forgotten ÷1000, a missing column;
  - UTC maps to the right local hour (07:00Z is 00:00 in SF and 04:00Z is 00:00 in NYC on Apr 1);
  - clock changes are handled (NYC on Nov 1 has 25 hours; SF on Mar 8 has 23);
  - month bounds, including December into January;
  - synthetic solar is zero at local night and peaks at local noon, and demand peaks in the evening, with real timestamps;
  - the old synthetic path is unchanged;
  - T10 on a small example;
  - all ten real clean files pass the loader.
- **Mutation check** (are the tests able to fail?): in a scratch copy I broke the code seven ways:
  - local hour taken in UTC;
  - no duplicate check;
  - no missing-hour check;
  - no zone check;
  - no unit check;
  - solar ignoring local time;
  - negative prices clipped to 0.

  Each break made at least one test fail (the UTC one made 3 fail). The unbroken code: 0 failures.
- **On every real run:** T1, T2, T3 and T11 pass for all 5 scenarios (`tests.csv` in each run folder).
- **T10 at full size:** SF April run three times (once in the batch, twice alone). `summary.csv`, `value.csv`, `dispatch.csv` and `tests.csv` are byte-identical.
- **Failures along the way:** no test failed on its first run, which is why I did the mutation check. One mistake of mine is described under "My mistakes caught" below.

## The ten runs (SPEC v1.0 defaults: N = 100, 10 kWh / 5 kW, λ = 0, α = 0, β = 0, B_min = 100 kW)

Real prices, **synthetic demand and solar**. Costs are for the whole group of 100 households over the month (negative = net earnings). VPP value = cost(S3) − cost(S4), annualized per household as in SPEC §5.4.

| Market | Month | Hours | Neg. price h | S1 $ | S2 $ | S3 $ | S4 $ | S4n $ | VPP value $ | $/household/yr | Below-min-bid h (S4) | Simult. household-h (max) | Checks | Run id |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sf | 2026-04 | 720 | 88 | 952.60 | 669.65 | -29.64 | -814.75 | -29.64 | 785.12 | 95.52 | 49 | 7313 | all pass | `20261212-153123673_28519_sf_2026-04` |
| sf | 2026-06 | 720 | 38 | 1,137.19 | 847.05 | 79.19 | -572.13 | 79.19 | 651.33 | 79.24 | 67 | 3543 | all pass | `20261212-153130823_28519_sf_2026-06` |
| sf | 2026-07 | 744 | 0 | 1,907.85 | 1,300.96 | 190.39 | -1,177.16 | 190.39 | 1,367.54 | 161.02 | 64 | 0 | all pass | `20261212-153138238_28519_sf_2026-07` |
| sf | 2026-08 | 744 | 0 | 2,498.06 | 1,675.88 | 237.53 | -1,669.88 | 237.53 | 1,907.40 | 224.58 | 74 | 0 | all pass | `20261212-153145370_28519_sf_2026-08` |
| sf | 2026-10 | 744 | 0 | 2,629.36 | 1,750.52 | 258.37 | -1,750.01 | 258.37 | 2,008.38 | 236.47 | 66 | 0 | all pass | `20261212-153152833_28519_sf_2026-10` |
| nyc | 2026-04 | 720 | 0 | 1,965.55 | 1,271.78 | 163.07 | -1,668.75 | 163.07 | 1,831.82 | 222.87 | 59 | 0 | all pass | `20261212-153159800_28519_nyc_2026-04` |
| nyc | 2026-06 | 720 | 0 | 2,446.24 | 1,539.80 | 179.18 | -2,345.46 | 179.18 | 2,524.64 | 307.16 | 60 | 0 | all pass | `20261212-153206763_28519_nyc_2026-06` |
| nyc | 2026-07 | 744 | 0 | 4,015.06 | 2,559.35 | 224.19 | -4,337.77 | 224.19 | 4,561.96 | 537.13 | 72 | 0 | all pass | `20261212-153213495_28519_nyc_2026-07` |
| nyc | 2026-08 | 744 | 0 | 2,480.87 | 1,532.83 | 205.66 | -2,229.61 | 205.66 | 2,435.27 | 286.73 | 66 | 0 | all pass | `20261212-153220313_28519_nyc_2026-08` |
| nyc | 2026-10 | 744 | 0 | 2,169.00 | 1,359.05 | 176.88 | -2,047.06 | 176.88 | 2,223.94 | 261.85 | 58 | 0 | all pass | `20261212-153227270_28519_nyc_2026-10` |

Wall time: 6.6–7.3 s per market-month (`run.json`); the whole batch took 71 s (15:31:23 to 15:32:34).

## What stands out

1. **All the VPP value is market access.** S4n equals S3 to the cent in every run, so coordination value = 0 at λ = 0. That is what T6 predicts: with the peak charge off and no feeder limit, nothing else links the houses.
2. **Most of that value is selling surplus solar, not battery trading.** With α = 0 a household on its own cannot sell anything, so S2 and S3 curtail all their surplus solar (S2 in SF April: 56,556 kWh curtailed, 0 exported; `summary.csv`), while S4 exports it at the wholesale price (65,768 kWh). The headline number therefore depends heavily on α. California households do get some export credit on their own, so the α = 0.5 and α = 1 checks in SPEC §3 should be run before any slide uses the value.
3. **Battery cycling at negative prices (SF April and June).** In negative-price hours the model curtails all solar, imports far more than demand and burns energy through battery losses by charging and discharging in the same hour, because it is paid for every kWh it imports. The checks below were run on S3 and S4 for SF April with a one-off script, not a saved run:
   - All 7,000 S4 cases happen in negative-price hours.
   - S3 has 7,000 in negative-price hours, plus 213 in hours priced at or above $0. Neither month has an hour at exactly $0, so those 213 must be ties: with no export allowed, burning energy costs the same as curtailing it.
   - Imports in the negative-price hours are 20,784 kWh against 3,751 kWh of demand, and battery losses are about 3,608 kWh.

   SPEC §5.3 allows this and asks for it to be reported, which it is. But a real battery cannot do both at once, and households on retail tariffs are not paid to consume. This needs a decision (see the questions below); I did not change the model.
4. **Below-minimum-bid hours:** 49–74 hours per month (out of 720–744) have the group exporting more than 0 but less than 100 kW. These are reported, as SPEC §5.2 says; the LP cannot block them.
5. **NYC July is the spike month:** the maximum day-ahead price is $847.79/MWh (`run.json`), and NYC July has the largest VPP value in the table.
6. Every number depends on synthetic demand and solar. The solar profile has the same shape in April and July (only random daily clouds change), so the differences between months come from prices, not from the seasons.

## Spec questions (not resolved here; for Jhon and Ian)

- **Q8, negative-price imports and simultaneous cycling.** Should a household or the VPP be paid to import at negative prices, and may the battery burn energy by charging and discharging in the same hour? Options:
  - keep it and report it (current v1.0);
  - forbid simultaneous charging and discharging (needs integer variables, or a check that this never pays);
  - cap imports at demand plus battery charging;
  - set the import price to max(p, 0) for households.
- **Q9, `simultaneous_hours` unit.** The output counts household-hours (summed over households), not clock hours. The column name suggests hours. Rename it, or define it in §9.
- **Q10, α for the headline.** Is α = 0 (no export income alone) the right baseline? It makes nearly all the VPP's value come from solar exports.
- **Q11, value annualization.** §5.4 multiplies one month by 8760/T. For a slide, the five-month average may be better than each month annualized on its own.

## My mistakes caught

- **Run-id suffix repeated.** `run.R` added `sample.int(9999, 1)` to each run id. The synthetic generators call `set.seed()`, so the "random" suffix repeated across runs (1905, 0977…). Folders stayed unique only because of the seconds in the timestamp. I found it in the first batch's output and fixed it (milliseconds plus the process id, without touching the random number generator). I deleted the first batch's ten folders and its index, then reran the batch with the final code. The first batch's numbers were identical (same SF April files, confirmed by T10).
- **A quoting slip in a one-off check:** an R one-liner failed on `'\.'` inside shell quotes. I moved it to a script file in the scratchpad. It touched no project files.

## Not done

- No commit or merge. The two extra SF April folders (`20261212-153036619_28000_…` and `20261212-153043884_28023_…`) are the T10 reruns; keep or delete them.
- The α, β, battery-size and λ checks were not run (the brief asked for defaults only).
