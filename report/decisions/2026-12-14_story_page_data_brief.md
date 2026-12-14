# Task: data layer for the project story page (Codex, Dec 14, 2026)

Claude Code is designing a public, scroll-style web page that presents the whole project (`story/index.html`). **Your part is the data:** one script that turns the repo's result files and logs into a single JSON file the page reads, plus a checker that later proves every number on the page comes from that JSON. You do not write the page.

## Your place
- **Write only:** `story/build_data.py`, `story/data.json`, `story/check_story.py`, `story/DATA_REPORT.md`, `report/process_log_codex.csv` (append your row), `.agent-scratch/`.
- Do **not** edit `story/index.html` (Claude Code is writing it now) or anything else in the repo. Do not open `private/` or `chatgpt/`.
- Git is read-only for you (`project/PARALLEL_BUILDS.md` §1).

## Read first
`AGENTS.md`; `README.md`; `final-paper/numbers.py` and `final-paper/REPORT.md` (your earlier work today: reuse its approach); `vpp/SPEC.md` §9 (output files); `report/index.html` (decision log D1–D28, mistakes caught); `report/process_log.csv` and `report/process_log_codex.csv`.

## Build `story/build_data.py` → `story/data.json`
Run with `/opt/anaconda3/bin/python3 story/build_data.py` from the repo root. Plain numbers (not pre-formatted strings), plus a `"sources"` object naming the file(s) behind each top-level key. Keys:

1. `headline`: for SF and NYC and α ∈ {0, 0.5, 1}: mean `value_per_household_year` (β = 0) over the five months from `vpp/results/R/*_py-profiles-1_a<α>_<mkt>_<month>/value.csv`; the five monthly values (month labels "Apr", "Jun", "Jul", "Aug", "Oct"); the same means from Python (`vpp/results/python/20261213T090325Z_<MKT>_<month>/value.csv`, β = 0 rows); the largest absolute R − Python gap; $500 sign-up payback years at α = 0 (500 ÷ mean).
2. `prices`: for each market, from `vpp/data/clean/<month>_<zone>.csv` (SF zone `SLAP_PGSF-APND`, NYC `N.Y.C.`), five months pooled: mean price by **local** hour of day (24 values, $/kWh; use the local-hour column if the file has one, otherwise convert UTC with America/Los_Angeles and America/New_York); overall mean; count of negative-price hours; the max price and its local date-time.
3. `reserve`: from `vpp/results/R/risk_py-profiles-1_sf_2026-04/` and `risk_py-profiles-1_nyc_2026-07/`: for multiplier 1, the per-day `cost_usd` series for R1 (20%) and R2 (40%) (date + value), and mean and worst day for each (for NYC also as net revenue = −cost).
4. `process`:
   - steps per day (Dec 1–14) by actor group: "Jhon", "Ian", "Claude Code", "Codex", "ChatGPT", "other", from both process logs (a row with several actors, for example "Jhon + Claude Code", counts once for each named group; document the rule);
   - total rows; rows with `ai_mistake_caught` = yes; the list of those rows (id, date, short step text);
   - number of decisions in the decision log of `report/index.html` (count the `<td>D<n></td>` rows) and the last decision id;
   - first and last recorded timestamps for Part 2 (Dec 11 onwards).
5. `build`: counts you can read from files only: number of R result folders on the shared profiles, Python result folders of the base stamp, R test files, Python test functions (count `def test_`), and the latest commit hash (`git rev-parse --short HEAD`).

## Build `story/check_story.py`
Usage: `/opt/anaconda3/bin/python3 story/check_story.py story/index.html`. It extracts every number shown in the page's visible text (ignore CSS and script), and for each says whether it matches a value in `data.json` after common rounding (whole dollars, cents, one decimal, percent), is a date, year or label (list them), or is **unmatched**. Exit code 1 if any number is unmatched and not whitelisted. Write the whitelist rules into DATA_REPORT.md. Test it on a small fake HTML in `.agent-scratch/` first (one matching number, one wrong number).

## Rules
- Never invent or estimate a number; every value comes from a file read by the script. If a file is missing, stop and report it.
- `data.json` must be ≤ 200 KB (round prices to 5 decimals, costs to cents).
- `DATA_REPORT.md`: what each key holds, its source, the checks you ran (for example SF α = 0 mean = average of its five months; α = 1 equals 0), anything surprising, and questions for Jhon.
- Log row in `report/process_log_codex.csv`: next C-id, `actor` = Codex, real times from `date`.

## Tools
`/opt/anaconda3/bin/python3` (pandas). No network, no installs.
