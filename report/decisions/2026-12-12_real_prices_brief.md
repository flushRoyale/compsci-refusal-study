# Brief as sent: real SF/NYC prices (parallel build, Dec 12 2026)

This is the task text both agents received, unchanged except for this header. Codex got it as its prompt, plus one line: "Your working directory is your own git worktree (branch prices-codex). Log as actor Codex, tool 'Codex gpt-6.2-astra (ultra)'." Problems found in this brief after the run, and the improved template: `project/PARALLEL_BUILDS.md`.

---


Same brief for Codex and Claude Code, Dec 12 2026. Each works alone in its own git worktree; Jhon compares the two and decides which goes into the project.

## Goal

Add a real-price input to `vpp/R/run.R` and run every v1.0 scenario on the real San Francisco (primary) and NYC (comparison) day-ahead prices, with the best process you can: tests first, checks on the data, no invented numbers.

## Read first

`AGENTS.md` (if present), `CLAUDE.md`, `vpp/SPEC.md` (v1.0, frozen: the math), `vpp/BRIEF.md` §4 and §8, `vpp/R/README.md`, `vpp/data/README.md`, `vpp/data/raw/SOURCES.md`. Do not open `vpp/python/`, `chatgpt/` or `private/`. Do not open any other worktree or folder outside your own working directory.

## What to build

1. **Price loader** (`vpp/R/R/prices.R` or similar): read `vpp/data/clean/<YYYY-MM>_<zone>.csv` for `--market sf` (zone `SLAP_PGSF-APND`, time zone America/Los_Angeles) or `--market nyc` (zone `N.Y.C.`, America/New_York). Timestamps in the files are **UTC** interval starts. Validate before use:
   - every hour of the local calendar month is present exactly once, sorted, no gaps or duplicates (handle clock changes correctly even though these five months have none);
   - prices are finite; negative prices are kept, never clipped;
   - `price_usd_per_kwh` equals `price_usd_per_mwh / 1000`;
   - the zone column matches the market.
   Fail loudly with a clear message on any violation.
2. **Local-time alignment.** The synthetic demand and solar generators (`R/synth.R`) assume hour index 1 = local midnight. With real prices the profiles must follow the **local clock hour** of each price timestamp (solar at midday local time, evening demand peak at 19:00 local). Do not shift or edit the prices.
3. **`run.R`:** new options `--market sf|nyc` and `--month YYYY-MM` (one of 2026-04, 2026-06, 2026-07, 2026-08, 2026-10), and a way to run all ten market-months in one call (`--month all` or a small driver script). Keep `--synthetic` working exactly as before. All SPEC v1.0 defaults (N = 100, E = 10, P = 5, 95/95, r = 0.2, e0 = 0.5E, λ = 0, α = 0, β = 0, B_min = 100, S_signup = 500) unless set on the command line.
4. **Labels and provenance.** Every output file says "real prices (CAISO SLAP_PGSF-APND / NYISO N.Y.C.), synthetic demand and solar". `run.json` records the market, month, price file path, its SHA-256, number of hours, number of negative-price hours, min/max price, seed, spec version and git commit.
5. **Outputs** in the SPEC v1.0 §9 format under `vpp/results/R/<run_id>/` with market and month in the run id.

## Tests (write them before the code)

- Loader tests on small hand-built fixture CSVs: a correct file passes; missing hour, duplicate hour, NA price, wrong zone, $/MWh vs $/kWh mismatch each fail with a clear message; negative prices survive unchanged; UTC to local hour is right for both markets (for example 2026-04-01T07:00:00Z is 00:00 in San Francisco, 2026-04-01T04:00:00Z is 00:00 in New York).
- Alignment test: with real-price timestamps, synthetic solar is zero at local night hours and peaks around local noon.
- The existing 37 R tests must still pass unchanged.
- On every real run: T1, T2, T3, T11 pass (they are written to `tests.csv`).
- T10 (reproducibility): running the same market-month twice gives identical `summary.csv` and `value.csv` numbers.

## Run

All ten market-months (SF and NYC × Apr, Jun, Jul, Aug, Oct 2026) at the v1.0 defaults. Record wall time per run.

## Deliver

- Code and tests in your worktree. **Do not commit, push, merge or touch any branch other than your own working tree.**
- `vpp/results/R/...` folders for the ten runs.
- `REAL_PRICES_REPORT.md` at the root of your worktree:
  - what you changed, file by file;
  - the test results (counts, with any failure and how you fixed it);
  - a table of the ten runs: market, month, hours, negative-price hours, total cost of S1, S2, S3, S4, S4n, total VPP value, value per household per year, below-minimum-bid hours, simultaneous-charge hours, all checks passed yes/no;
  - anything surprising in the data or results, and any place where the spec was unclear (do not resolve spec questions yourself; list them);
  - your own mistakes caught along the way.
- One row appended to your worktree's `report/process_log.csv` (next id, real clock times, `ai_mistake_caught` filled honestly).

Every number in the report must come from a file you produced. Never invent or estimate a number.

## Tools

R: `/opt/anaconda3/envs/vpp-r/bin/Rscript` (R 4.4, packages highs, Matrix, testthat, jsonlite). Run tests from `vpp/R`: `Rscript -e 'testthat::test_dir("tests/testthat")'`. Ask before installing anything; base R plus those packages should be enough (time-zone conversion works with base `as.POSIXct(..., tz = "UTC")` and `format(..., tz = "America/Los_Angeles")`).
