# Story page data

Run these commands from the repository root.

```sh
/opt/anaconda3/bin/python3 story/build_data.py
/opt/anaconda3/bin/python3 story/check_story.py story/index.html
```

The builder reads archived files and does not run either model. It writes plain JSON numbers and a `sources` object listing repository-relative inputs for each section. Missing input files, missing or ambiguous headline rows, and inconsistent reserve summaries stop the build before it writes a new snapshot.

| Key | Contents and source |
| --- | --- |
| `headline` | `sf` and `nyc`, each keyed by `"0"`, `"0.5"`, and `"1"`. Each entry has `alpha`, `beta`, `r_mean`, `python_mean`, and `r_monthly` / `python_monthly` keyed by Apr, Jun, Jul, Aug, and Oct. Values are USD per household per year. The means weight the five months equally. The builder reads the archived shared-profile R and base-stamp Python `value.csv` files, selecting β = 0 and checking profiles in each `run.json`. The shared R manifests also supply `design` values for fleet size, minimum bid, and battery energy and power. It retains precision for `max_monthly_gap` and `max_mean_gap`. The `"0"` entries also have `payback_years`, calculated as the archived `signup_usd` divided by the unrounded R mean. |
| `prices` | `hourly_mean` has 24 entries indexed by local hour from midnight. It pools the five cleaned monthly files in each market and uses the timestamp converted to Los Angeles or New York time where no `local_hour` column is present. Also includes `overall_mean`, `negative_hours`, `max_price`, and `max_local_datetime` with UTC offset. Prices are USD/kWh rounded to five decimals. Negatives and the maximum are identified before rounding. Ties for the peak use the first occurrence in source order. |
| `reserve` | `sf` April and `nyc` July, each keyed by `R1` and `R2`. Includes `reserve_fraction`, `daily` with date and `cost_usd`, `mean_cost_usd`, `worst_cost_usd`, and `worst_date` at multiplier 1. NYC also includes daily, mean, and worst net revenue, calculated by negating cost. Daily and summary dollars are rounded to cents after calculation. The inputs are the shared-profile R stress folders’ `daily.csv`, `summary.csv`, and `run.json`. |
| `process` | `steps_by_day` covers Dec 1–14. A CSV row credits each named actor group once, so Jhon + Claude Code credits both. A row without a named group counts as other. `total_rows` and `mistake_count` count physical rows across both logs, including Codex rows already copied into the main log. `mistakes` contains ID, date and the first 160 characters or fewer of the step. `decision_count` and `last_decision_id` come from report HTML table cells. `first_part2` and `last_part2` select the earliest and latest recorded date/time pairs from Dec 11 onward, skipping blank times and preserving the recorded time source and row ID. |
| `build` | `r_result_folders` counts R directories with the shared-profile tag, including the two reserve folders. `python_result_folders` counts directories with the base stamp, including its Q8 diagnostic. `r_test_files` counts `test-*.R` under testthat. `python_test_functions` counts source lines declaring `def test_` under `vpp/python/`, without collecting or running tests. `commit` is the result of read-only `git rev-parse --short HEAD` at generation. |

## Number checker

The checker reads text nodes from the supplied HTML and ignores comments, attributes, CSS, scripts, templates, and elements hidden by `hidden` or inline `display: none` / `visibility: hidden`. For each numeric token it reports a matching JSON path, a whitelist category, or `UNMATCHED`. It accepts exact numeric values and half-up rounding to whole units, one decimal, or two decimals. Percentages match fractional JSON values multiplied by 100. The program exits with status 1 if any token is unmatched.

Whitelist rules:

- Dates in ISO or named-month form and clock times with hours and minutes and optional seconds.
- Standalone years 1968 and 2026, from the Becker citation and project year.
- Project labels for the course ECON 630-02, Parts 1–2, shared profiles, version numbers, scenarios S1–S5 and S4n, strategies R1–R3, test labels T1–T16, question labels Q1–Q10, decision labels D1–D28, L/C log IDs, Powerwall 3, and Qwen3.5-9B.

- CAISO tariff references §4.17.5.1 and §4.17.3(g), as cited in the story.

This is a numeric inventory for static HTML. Different quantities can share a rounded value, so review the reported JSON paths against each claim. For text inserted by JavaScript, check a saved snapshot containing that text. The checker does not execute JavaScript or compute visibility from stylesheet rules.

## Verification

- SF α = 0 averages $125.42 in R, consistent with the five monthly exports. Full-credit results round to $0.00 in both markets and both languages. Tiny floating-point residuals are retained. The largest monthly cross-language gap is below $0.000002 per household per year. This comparison covers annualized value.
- The SF price data has 126 negative hours and the NYC sample has none. Both maximum prices occur at 18:00 local. Each market has 24 pooled hourly averages.
- All four daily reserve series reproduce their archived summary means and worst days before rounding. In NYC, worst-day revenue falls from $30.88 to $26.80 with the higher reserve.
- The builder found 28 decision rows through D28, 32 shared-profile R result folders, 11 base-stamp Python folders, five R test files, and 26 Python test functions. Every listed source path was checked and the JSON fits the 200 KB limit.
- The scratch HTML with $125, 50%, a date and a scenario label exits 0. The fixture with $987654 exits 1 and identifies that amount. An initial positive fixture exposed the missing numeric α field for matching 50%. The build now exports both archived run parameters as numeric fields. The story appeared during final verification. The first static audit flagged fleet size, the minimum bid and two tariff references. The builder now sources the design numbers from the R manifests, and the checker recognizes the cited tariff sections. The final static audit result is recorded below.

## Questions for Jhon

- Should the story present physical log rows, as requested here, or use a later metric for unique work steps that removes the explicitly merged Codex rows?
- Should the page count the Python Q8 diagnostic and the two R reserve folders in the displayed build inventory, or label a separate count of headline market-month runs?

The static audit of the current `story/index.html` exited 0 with zero unmatched numbers. Its chart adapter was still a placeholder and the page referenced `data.js`; the page owner still needs to wire it to `data.json` and audit the rendered chart labels. The page was not edited in this task.

## Round 2 price data

Each market now includes `daily`, a date-ordered series with one `date`, `min`, `mean`, and `max` entry per local calendar day. The statistics use the same five cleaned hourly CSVs and local time zones as the existing hourly series. Daily prices use the builder's existing five-decimal USD/kWh rounding. Each market also includes `hours_above_20c`, a strict count above $0.20/kWh using unrounded prices, and `share_negative`, the count below zero divided by all sampled hours and rounded to four decimals.

An independent CSV check covered all 153 dates and 3,672 hourly observations per market. The largest daily max matched the existing market max ($0.26081/kWh in SF and $0.84779/kWh in NYC). SF had 3 hours above $0.20/kWh and a negative-price share of 0.0343. NYC had 40 hours above $0.20/kWh and a negative-price share of 0.0000. Existing price fields matched the prior snapshot, and the rebuilt JSON was 73,853 bytes.

The scratch check first failed on the missing `daily` key before implementation. An exact comparison against decimal rounding then identified five halfway values that rounded differently in floating-point arithmetic. The final check compares each published statistic with the unrounded decimal result within half of the last reported digit, allowing for source precision. The page checker was deferred as requested.
