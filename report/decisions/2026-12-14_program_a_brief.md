# Task: Program A (upfront incentive) numbers from the R side (Codex, Dec 14, 2026)

Context: after the Dec 14 meeting, Jhon and Ian extend the project to "how much value does market access create, and who gets it", under two VPP payment designs (`vpp/PROPOSAL_market_access.md`, Ian). **Program A** pays the household an upfront amount U once; the aggregator then sells the fleet at wholesale for 10 years. Program A needs no new model run: it is arithmetic on the existing value results. Ian computes the same numbers from Python; your R-side numbers are the cross-check, so stay independent.

## Your place
- **Write only:** `vpp/analysis/program_a/` (new: `program_a.py`, `program_a.csv`, `program_a_summary.json`, `REPORT.md`), your row in `report/process_log_codex.csv`, `.agent-scratch/`.
- **Read only R-side results:** `vpp/results/R/*_py-profiles-1_a{0,0.5,1}_{sf,nyc}_2026-*/value.csv` and `run.json`. **Do not open `vpp/python/` or `vpp/results/python/`** (independence: Ian computes the same from Python). Do not open `private/` or `chatgpt/`. Do not edit anything else (Claude Code is editing `story/` and `deck/`).
- Git is read-only (`project/PARALLEL_BUILDS.md` §1).

## Read first
`AGENTS.md`; `vpp/PROPOSAL_market_access.md` (Program A section and open question 5); `vpp/SPEC.md` §5.4 (value accounting); `story/build_data.py` (how the R value files are already read).

## Definitions (fixed; do not change them)
For each market m ∈ {sf, nyc} and α ∈ {0, 0.5, 1}, with β = 0:
- M_k = `value_per_household_year` for month k ∈ {Apr, Jun, Jul, Aug, Oct} (USD per household per year).
- M = mean of the five M_k (equal weights).
- Horizon T = 10 years; payments at the end of each year; discount rates r ∈ {0, 0.03, 0.07} (0 is the base case; 3% and 7% are labelled assumptions, not sourced).
- Break-even upfront payment U*(r) = Σ_{t=1..10} M / (1+r)^t. (At r = 0, U* = 10·M.)
- For an upfront payment U: household share of 10-year value = U / U*(r); aggregator 10-year margin = U*(r) − U; payback years = U / M at r = 0; discounted payback = the smallest t ≤ 10 with Σ_{s=1..t} M/(1+r)^s ≥ U, else "not within 10 years".
- U grid: {0, 250, 500, 750, 1000, 1500, 2000, 3000}; U = 500 is the base (Sunrun / Ava Resilient Home example).
- Risk for the aggregator (who carries price risk under Program A): min, max and mean of M_k; population standard deviation and coefficient of variation (sd / M); "worst-month world" = 10 × min M_k and whether it still covers U = 500; "best-month world" = 10 × max M_k.
- At α = 1, M = 0: U* = 0, shares undefined (write blank), payback "never".

## Build
1. `program_a.py` (run `/opt/anaconda3/bin/python3 vpp/analysis/program_a/program_a.py` from the repo root): reads the R value files, checks each run's `run.json` (profiles `py-profiles-1`, β = 0, the α in the folder name), computes everything above, writes:
   - `program_a.csv`: long format, one row per (market, α, r, U) with M, U*, household share, aggregator margin, payback, discounted payback;
   - `program_a_summary.json`: per (market, α): M, the five M_k, U*(0), U*(0.03), U*(0.07), base-case U = 500 results, and the risk block; plus `sources`.
2. Tests before prose, recorded in `REPORT.md`:
   - SF α = 0: M equals the mean of its five M_k; U*(0) = 10·M;
   - payback at U = 500 equals the `signup_payback_years` implied by the R files (500 / M) to rounding;
   - U*(0.03) < U*(0) and U*(0.07) < U*(0.03);
   - α = 1 gives M = 0 (to floating-point residuals) and "never".
3. `REPORT.md`: method, the base-case table (market × α: M, U*(0), U*(0.03), U*(0.07), share of $500, payback, monthly min / max, CV), the tests and their results, anything surprising, questions for Jhon. Every number in it comes from the CSV or JSON.

## Rules
- Never invent or estimate a number. No new citations; the discount rates are labelled as assumptions.
- Log row in `report/process_log_codex.csv`: next C-id, `actor` = Codex, real times from `date`.

## Tools
`/opt/anaconda3/bin/python3` (pandas). No network, no installs.
