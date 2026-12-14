# Task: Program A numbers from the Python side, independent cross-check (Codex, Dec 14, 2026)

Context: Jhon and Ian extend the project to "how much value does market access create, and who gets it" under two VPP payment designs (`vpp/PROPOSAL_market_access.md`, Ian). **Program A** pays the household an upfront amount U once; the aggregator sells the fleet at wholesale for 10 years. It is arithmetic on existing value results. The same numbers were already computed from the R results by another agent; **you compute them from Ian's Python results, independently**, so the two can be compared afterwards.

## Your place
- **Write only:** `vpp/analysis/program_a_python/` (new: `program_a_py.py`, `program_a_py.csv`, `program_a_py_summary.json`, `REPORT.md`), your row in `report/process_log_codex.csv`, `.agent-scratch/`.
- **Read only:** `vpp/results/python/20261213T090325Z_{SF,NYC}_2026-*/` (`value.csv`, `run.json`) and, for one extra section, `vpp/results/python/20261213T095505Z_*_pw3/`; `vpp/PROPOSAL_market_access.md`; `AGENTS.md`.
- **Do not open:** `vpp/analysis/program_a/`, `vpp/results/R/`, `vpp/R/`, `story/`, `final-paper/`, `deck/`, `report/index.html`, `README.md`, `report/real_prices_validation/`, `private/`, `chatgpt/`. They hold the other side's numbers; seeing them first would make the cross-check worthless. Your command log is audited for this.
- Git is read-only (`project/PARALLEL_BUILDS.md` §1).

## Definitions (fixed; do not change them)
For each market m ∈ {SF, NYC} and α ∈ {0, 0.5, 1}, with β = 0 (rows of `value.csv` with beta = 0):
- M_k = `value_per_household_year` for month k ∈ {Apr, Jun, Jul, Aug, Oct} (USD per household per year).
- M = mean of the five M_k (equal weights).
- Horizon T = 10 years; payments at the end of each year; discount rates r ∈ {0, 0.03, 0.07} (0 is the base case; 3% and 7% are labelled assumptions, not sourced).
- Break-even upfront payment U*(r) = Σ_{t=1..10} M / (1+r)^t. (At r = 0, U* = 10·M.)
- For an upfront payment U: household share of 10-year value = U / U*(r); aggregator 10-year margin = U*(r) − U; payback years = U / M at r = 0; discounted payback = the smallest t ≤ 10 with Σ_{s=1..t} M/(1+r)^s ≥ U, else "not within 10 years".
- U grid: {0, 250, 500, 750, 1000, 1500, 2000, 3000}; U = 500 is the base (Sunrun / Ava Resilient Home example).
- Risk for the aggregator: min, max and mean of M_k; population standard deviation and coefficient of variation (sd / M); "worst-month world" = 10 × min M_k and whether it covers U = 500; "best-month world" = 10 × max M_k.
- At α = 1, M = 0 (to floating-point residuals): U* = 0, shares undefined (blank), payback "never".

## Build
1. `program_a_py.py` (run `/opt/anaconda3/bin/python3 vpp/analysis/program_a_python/program_a_py.py` from the repo root): reads the base-stamp Python `value.csv` files, checks each `run.json` (market, month, base battery), computes everything above and writes:
   - `program_a_py.csv`: long format, one row per (market, α, r, U) with columns `market, alpha, discount_rate, upfront_usd, annual_value_usd, break_even_upfront_usd, household_share, aggregator_margin_usd, payback_years, discounted_payback_years` (market in lower case: `sf`, `nyc`);
   - `program_a_py_summary.json`: per market (`sf`, `nyc`) and α (`"0"`, `"0.5"`, `"1"`): `annual_value_usd`, `monthly_value_usd` (keys `2026-04` … `2026-10`), `break_even_upfront_usd` (keys `"0"`, `"0.03"`, `"0.07"`), `base_upfront` (per rate: break-even, household_share, aggregator_margin_usd, payback_years, discounted_payback_years), `risk` (min_usd, max_usd, mean_usd, population_sd_usd, coefficient_of_variation, worst_month_world_usd, worst_month_covers_base_upfront, best_month_world_usd); plus `sources`.
2. **Extra, Python only:** the same base-case block for the Powerwall 3 runs (`20261213T095505Z_*_pw3`, battery 13.5 kWh / 11.5 kW) under a separate key `powerwall3` in the JSON, labelled "Python only, no R counterpart; single power limit 11.5 kW overstates charging (datasheet: 5 kW)".
3. Tests before prose, recorded in `REPORT.md`: SF α = 0 mean equals the mean of its five months; U*(0) = 10·M; payback at U = 500 consistent with the files' `signup_payback_years` (500 / M); U*(0.07) < U*(0.03) < U*(0); α = 1 gives "never".
4. `REPORT.md`: method, base-case table (market × α: M, U*(0), U*(0.03), U*(0.07), share of $500, payback, monthly min–max, CV), the Powerwall 3 section, tests, anything surprising, questions. Every number from your CSV or JSON.

## Rules
- Never invent or estimate a number. No new citations.
- Log row in `report/process_log_codex.csv`: next C-id, `actor` = Codex, real times from `date`.

## Tools
`/opt/anaconda3/bin/python3` (pandas). No network, no installs.
