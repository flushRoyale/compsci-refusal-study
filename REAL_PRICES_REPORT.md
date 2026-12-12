# Real day-ahead prices in the R VPP model

All 10 market-months passed the requested feasibility checks. San Francisco is the primary market and NYC is the comparison. The runs use **real prices (CAISO SLAP_PGSF-APND / NYISO N.Y.C.), synthetic demand and solar**. Each monthly optimization sees its full day-ahead price series. The measured value is a wholesale benchmark under those prices and profiles. [Run index and full-precision results](report/real_prices_validation/runs.csv)

## Monthly results

Scenario columns give total monthly cost in dollars for the group of 100 households. A negative cost means net wholesale revenue. Group VPP value is S3 cost minus S4 cost. The per-household figure annualizes that month's value. The bid and cycling columns refer to S4. “Cycling h” counts distinct clock hours when any battery charged and discharged simultaneously, and “Cycling HH-h” counts each affected household in each such hour. “Bid h” counts clock hours with positive fleet net exports below the modeled 100 kW bid. Each month links to its output folder.

| Market | Month | Hours | Negative h | S1 $ | S2 $ | S3 $ | S4 $ | S4n $ | Group VPP $ | $/HH/year | Bid h | Cycling h | Cycling HH-h | Wall s | All checks passed |
|:--|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|:--|
| SF | [2026-04](vpp/results/R/20261212-153446_1905_sf_2026-04/) | 720 | 88 | 952.60 | 669.65 | -29.64 | -814.75 | -29.64 | 785.12 | 95.52 | 49 | 70 | 7000 | 6.88 | Yes |
| SF | [2026-06](vpp/results/R/20261212-153453_1905_sf_2026-06/) | 720 | 38 | 1,137.19 | 847.05 | 79.19 | -572.13 | 79.19 | 651.33 | 79.24 | 67 | 31 | 3100 | 6.57 | Yes |
| SF | [2026-07](vpp/results/R/20261212-153500_0977_sf_2026-07/) | 744 | 0 | 1,907.85 | 1,300.96 | 190.39 | -1,177.16 | 190.39 | 1,367.54 | 161.02 | 64 | 0 | 0 | 6.75 | Yes |
| SF | [2026-08](vpp/results/R/20261212-153507_0977_sf_2026-08/) | 744 | 0 | 2,498.06 | 1,675.88 | 237.53 | -1,669.88 | 237.53 | 1,907.40 | 224.58 | 74 | 0 | 0 | 6.95 | Yes |
| SF | [2026-10](vpp/results/R/20261212-153514_0977_sf_2026-10/) | 744 | 0 | 2,629.36 | 1,750.52 | 258.37 | -1,750.01 | 258.37 | 2,008.38 | 236.47 | 66 | 0 | 0 | 6.72 | Yes |
| NYC | [2026-04](vpp/results/R/20261212-153520_1905_nyc_2026-04/) | 720 | 0 | 1,965.55 | 1,271.78 | 163.07 | -1,668.75 | 163.07 | 1,831.82 | 222.87 | 59 | 0 | 0 | 6.60 | Yes |
| NYC | [2026-06](vpp/results/R/20261212-153527_1905_nyc_2026-06/) | 720 | 0 | 2,446.24 | 1,539.80 | 179.18 | -2,345.46 | 179.18 | 2,524.64 | 307.16 | 60 | 0 | 0 | 6.51 | Yes |
| NYC | [2026-07](vpp/results/R/20261212-153534_0977_nyc_2026-07/) | 744 | 0 | 4,015.06 | 2,559.35 | 224.19 | -4,337.77 | 224.19 | 4,561.96 | 537.13 | 72 | 0 | 0 | 7.01 | Yes |
| NYC | [2026-08](vpp/results/R/20261212-153541_0977_nyc_2026-08/) | 744 | 0 | 2,480.87 | 1,532.83 | 205.66 | -2,229.61 | 205.66 | 2,435.27 | 286.73 | 66 | 0 | 0 | 6.91 | Yes |
| NYC | [2026-10](vpp/results/R/20261212-153548_0977_nyc_2026-10/) | 744 | 0 | 2,169.00 | 1,359.05 | 176.88 | -2,047.06 | 176.88 | 2,223.94 | 261.85 | 58 | 0 | 0 | 7.00 | Yes |

Wall time covers reading and validating prices, generating profiles, solving all scenarios, checking feasibility and writing the CSVs. Each manifest records elapsed seconds immediately before its own write. Monetary figures in the table are rounded to cents. [Unrounded table](report/real_prices_validation/runs.csv)

## What the results show

- S4n and S3 have equal total costs in every run. With the default peak charge of zero, the reported coordination value is $0 and the entire S3–S4 difference comes from access to the wholesale export price. With the default household share of zero, the annual household payment from that value is also $0. The one-time sign-up payment is accounted for separately. [Value and payment fields](vpp/results/R/20261212-153446_1905_sf_2026-04/value.csv) · [All months](report/real_prices_validation/runs.csv)
- SF April had 88 negative-price hours and SF June had 38. These were the only months with negative prices or simultaneous S4 cycling. In April, 7,000 household-hours of cycling occurred in 70 clock hours. Every S4 run exported below the bid threshold in some hours. The modeled market-access value includes those hours because the frozen LP checks aggregate installed power and treats hourly minimum bids as a diagnostic. [Dispatch measures by run](report/real_prices_validation/runs.csv)
- NYC July had the highest monthly fleet value, $4,561.96, or $537.13 per household per year on an annualized basis. SF October reached $236.47 on the same basis. SF June had the lowest annualized value, $79.24. Each figure extrapolates one selected month's prices and synthetic profiles. [Run index](report/real_prices_validation/runs.csv)

## Inputs and reproducibility

The runs used SPEC v1.0 defaults and the synthetic generator's seed of 42. Each market-month resets the seed, giving matched synthetic households and weather shapes across the two cities for the same month. A local calendar boundary determines which UTC intervals belong to a month. Elapsed UTC hours determine order, and each interval's local hour and date set demand, solar and the daily cloud draw. Raw ZIPs and tracked clean files were used as supplied. [Example manifest](vpp/results/R/20261212-153446_1905_sf_2026-04/run.json) · [Input and archive hashes](report/real_prices_validation/inputs.csv)

For T10, I checked each raw ZIP against its downloaded entry in the acquisition ledger, then ran the existing offline cleaners on those archives into a fresh directory. Each rebuilt price CSV matched its tracked counterpart byte for byte. I ran the same R entry point on that directory at the same defaults. Across all 10 repeats, `summary.csv`, `value.csv`, `dispatch.csv` and `tests.csv` were byte-identical. The manifests also agreed after excluding run ID and wall time. A separate check matched all R input price bits, all dispatch price tokens, and all manifest price extrema to the clean CSVs. [Archive and clean checks](report/real_prices_validation/inputs.csv) · [Paired output hashes](report/real_prices_validation/replay.csv) · [Audit totals](report/real_prices_validation/audit.log)

Run the full batch from the worktree root with the following command.

```sh
/opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla vpp/R/run.R --month all
```

## Tests, failures and corrections

| Check | Result | Evidence |
|:--|:--|:--|
| Existing suite before changes | 37 cases, 67 expectations passed | [Baseline](report/real_prices_validation/baseline.log) |
| New fixtures before implementation | 13 failed expectations and 3 case errors. The real loader and runner mode were still absent. | [Initial failures](report/real_prices_validation/red.log) |
| First implementation | 12 failed expectations and 3 case errors in the new tests. The text reader treated a normal trailing newline as an empty observation. Enabling ordinary CSV blank-line handling fixed it. | [Parser failures](report/real_prices_validation/suite-first.log) |
| Check-ID assertion | 1 failed expectation compared an R table object's class with a matrix. I changed the test to compare the exact multiset of scenario/check pairs. The interim suite then passed. | [Assertion failure](report/real_prices_validation/suite-second.log) · [Interim pass](report/real_prices_validation/suite.log) |
| Price precision | An independent decimal read detected last-digit changes in the first batch's dispatch prices. Using base R to parse both sides initially masked the issue. The revised fixture failed 3 expectations covering loaded prices, extrema and exported text. I used a round-trip decimal parser, retained the source import-price tokens and increased manifest precision, then reran all months. | [First-batch results](report/real_prices_validation/first-batch.log) · [Price differences](report/real_prices_validation/first_batch_precision.csv) · [Same-parser test](report/real_prices_validation/precision-same-parser.log) · [Failing precision test](report/real_prices_validation/price-precision.log) |
| Final R suite | 43 cases and 118 expectations passed, including all 37 original cases. Zero failures, warnings or skips. The new cases cover both local midnights, signed prices and unit errors, missing/duplicate/unsorted hours, spring and fall clock changes, local solar and demand peaks, CLI validation, output labeling and repeatability. | [Suite counts](report/real_prices_validation/final-suite.log) |
| Saved real-run checks | 200/200 passed across S1, S2, S3, S4 and S4n. Every run has T1 energy balance, T2 battery/curtailment limits and dynamics, T3 terminal SOC and T11 unpaid export. | [Per-run pass counts](report/real_prices_validation/runs.csv) |
| Synthetic compatibility | The original and final CLI produced byte-identical summary, value, dispatch and check CSVs on the fixed synthetic regression run. All stable manifest fields matched. | [Before/after hashes](report/real_prices_validation/synthetic_regression.csv) |

The final runs used HiGHS 1.15.1 through the R package `highs` 1.14.0.2. Initial attempts to query the solver version omitted the model/solver handle. A raw-connection trial also failed because R's CSV reader requires a text connection. Both were setup errors. HiGHS printed a callback deprecation notice during testing. [Tool notes](report/real_prices_validation/tool-notes.log) · [Run manifest](vpp/results/R/20261212-153446_1905_sf_2026-04/run.json)

## Questions for the spec owners

- **Scope of the T5 closed-form comparison.** With a negative import price, the LP can profit from curtailing usable solar and buying more energy. T11's hand example allows that choice. The S2 expression in T5 prices residual demand after usable solar and can give a different cost in those hours. Should the written closed-form test have a price-domain qualification? The runs use the existing frozen optimization and the unchanged benchmark tests. [Feasibility and benchmark tests](vpp/R/tests/testthat/test-benchmarks.R) · [Frozen specification](vpp/SPEC.md)
- **Unit of simultaneous cycling.** The output spec calls the field `simultaneous_hours`, while the existing R counter sums across households and intervals. The table gives both units and preserves the historical column for comparison. The owners can select the cross-language reporting convention. [R counter](vpp/R/R/checks.R) · [Run columns](vpp/results/R/20261212-153446_1905_sf_2026-04/summary.csv)
- **Market interpretation.** The comparison applies the frozen minimum bid in both cities. The project flags the CAISO bid assumption and sign-up payment for external verification before slides. The NYC results use the same modeled threshold and make no claim about NYC's actual participation rule. [Frozen specification](vpp/SPEC.md) · [NYC assumptions](vpp/results/R/20261212-153534_0977_nyc_2026-07/run.json)

## Files changed

| File or output | Change |
|:--|:--|
| [R/prices.R](vpp/R/R/prices.R) | Added market mapping, complete local-month validation, unit and zone checks, decimal parsing, price hashing and local clock fields. |
| [R/synth.R](vpp/R/R/synth.R) | Added local-hour and local-date inputs to the existing demand and solar generators. The synthetic-only path still uses its original index and seed sequence. |
| [run.R](vpp/R/run.R) | Added real single-month and batch modes, battery parameter options, timestamped dispatch, both cycling counts, input/code provenance and a failing exit status for failed real checks. |
| [test-prices.R](vpp/R/tests/testthat/test-prices.R) | Added hand-specified price/calendar fixtures, data rejection and profile alignment checks, CLI output and repeatability tests. |
| [R README](vpp/R/README.md) | Documented commands, defaults, units and outputs. |
| [R results](vpp/results/R/) | Each linked market-month contains its summary, value, sampled dispatch, checks and manifest. Each manifest records base commit `abc7e62d3d7199469232145355f602ba10a344ea` and SHA-256 hashes for the uncommitted R code used. |
| [Validation evidence](report/real_prices_validation/) | Saved the test attempts, synthetic regression hashes, preliminary precision discrepancies, input hashes, T10 comparisons and table source. |
| [Process log](report/process_log.csv) | Appended the timed Codex handoff entry with the mistakes caught. |
| [Real prices report](REAL_PRICES_REPORT.md) | Collected the ten-run comparison, reproducibility evidence and open questions in this worktree. |

## Additions after review (Claude Code, Dec 12, 15:44–15:55 PST)

Jhon chose this build (Codex, GPT-6.2-Astra at ultra) over an independent Claude Code build of the same task, with the three additions below. How and why: [decision record](report/decisions/2026-12-12_real_prices_build.md). The code exactly as Codex delivered it is the first commit on branch `prices-codex`; these additions are a separate commit.

1. **Run-id fix.** `run.R` added `sample.int(9999, 1)` to each run id, but the synthetic generators call `set.seed()`, so the "random" part repeated (1905, 0977 in the table above). Folder creation was already collision-safe (atomic, with a retry loop), so nothing was overwritten. The id is now the time to the millisecond plus the process id. The ten runs above were **not** rerun: the change only affects folder names, and the validation evidence points to these folders. Their `run.json` code hashes match the delivered commit. Tests after the fix: 43/43 pass.
2. **Mutation check.** In a scratch copy, the price code was broken eight ways (UTC instead of local hour, no duplicate, completeness, zone, unit or sort check, solar ignoring local time, negative prices clipped). Every break made at least one of the new tests fail. [Mutation log](report/real_prices_validation/mutation_check.log)
3. **Cross-build check.** The independent Claude build gave the same results: across all ten market-months, 490 summary and value numbers and every hourly dispatch value agree within 1.1e-16. [Comparison](report/real_prices_validation/cross_build_comparison.log)
4. **Findings for Jhon and Ian** (from the Claude build's review; they need decisions before any slide uses the value):
   - **Negative prices, Q8.** In SF April's negative-price hours, the model curtails all solar (23,937.5 kWh), imports 20,784.1 kWh against 3,751.3 kWh of demand, and burns about 3,608 kWh through battery losses by charging and discharging in the same hour, because it is paid for every kWh imported. All 7,000 S4 cycling household-hours fall in negative-price hours. S3 has 7,213: 7,000 in negative-price hours plus 213 ties in hours priced at or above $0, where burning energy costs the same as curtailing it. SPEC §5.3 allows and reports this, but a real battery cannot charge and discharge at once, and retail households are not paid to consume. Options: keep and report it; forbid simultaneous cycling; cap imports; or price household imports at max(p, 0). [Check and numbers](report/real_prices_validation/negative_price_check.log)
   - **The headline depends on α, Q10.** With α = 0 a household on its own can sell nothing, so S2 and S3 curtail all surplus solar. In SF April, S2 curtails 56,556 kWh and exports 0, while S4 exports 65,768 kWh at the wholesale price ([summary](vpp/results/R/20261212-153446_1905_sf_2026-04/summary.csv)). Most of the "market access" value is therefore surplus solar sold at all. California households do get some export credit on their own, so run the α = 0.5 and α = 1 checks (SPEC §3) before any slide.
   - **Annualizing, Q11.** §5.4 scales one month by 8760/T. For a slide, an average over the five months may be fairer than each month annualized on its own.
   - **T5 formula (Codex's question, confirmed).** The closed form for S2 in §8 T5 is wrong in negative-price hours: the T11 hand example gives −0.10 $ from the LP and −0.08 $ from the formula. The fix (proposed SPEC v1.0.1) is to limit the formula to hours with p ≥ 0 and, for p < 0, cost_t = p_t · d_t (curtail all solar, import all demand). This needs Jhon's OK.
