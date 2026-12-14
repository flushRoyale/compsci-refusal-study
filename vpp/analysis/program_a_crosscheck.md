# Program A cross-check: R side vs Python side (Dec 14, 2026)

**Update (Dec 14, 15:07):** Ian made his own Python Program A report the R side's measures too; on R's definitions it matches **144 of 144 grid rows and 48 of 48 risk values**, including payback at U = 0 (`vpp/VALIDATION.md`, Program A). **The project cites Ian's Python Program A** (`vpp/python/program_a.py`); the R-side analysis is the independent check, and the Codex Python run below was Jhon's own verification. The U = 0 difference below came from my brief's ambiguous definition and is resolved by naming both conventions.

Two separate Codex sessions computed Program A (upfront incentive) from the same written definitions:
- **R side** (`vpp/analysis/program_a/`, Codex log C18): from `vpp/results/R/*_py-profiles-1_*`.
- **Python side** (`vpp/analysis/program_a_python/`, Codex log C19): from Ian's `vpp/results/python/20261213T090325Z_*`, with the R results and the R-side analysis off-limits (brief: `report/decisions/2026-12-14_program_a_python_brief.md`).

Compared by `vpp/analysis/program_a_crosscheck.py` (rows matched on market, α, discount rate, upfront payment; dollars and shares pass when |py − r| ≤ max($1e-4, 1e-6·|r|); payback columns must match exactly). Row-by-row result: `vpp/analysis/program_a_crosscheck.csv`.

## Result
- **144 rows compared, 132 pass. Largest dollar difference: 5.65e-06 USD** (per household, over ten years).
- **12 rows differ, all at upfront payment U = 0, in `discounted_payback_years` only:** the R side reports 0 ("recovered immediately"), the Python side reports 1 (the literal rule "smallest year t ≥ 1 with cumulative value ≥ U"). This is an ambiguity in the brief's definition at U = 0, not a numeric disagreement. U = 0 is not used anywhere in the talk, page or slides. Kept as a failure in the CSV, not hidden.
- Every number on the story page and backup slide B3 (break-even, shares, paybacks, worst-month decade) is the same on both sides.

## Independence, honestly
- The Python-side session read `CLAUDE.md` first, as `AGENTS.md` tells every agent to. `CLAUDE.md` states the rounded headline values (SF $125 / $81 / $0, NYC $306 / $200 / $0), so that session had seen the rounded value per home before computing. It did not open the R results, the R-side Program A analysis, the story page, the paper or the deck (command log audited: `.agent-scratch/codex_progapy.log`, local only).
- Both sessions are the same agent type (Codex) working from the same definitions, so this checks the arithmetic and the inputs, not the choice of definitions.

## Python only: Powerwall 3
The Python side also computed Program A for Ian's Powerwall 3 runs (13.5 kWh, single 11.5 kW limit, which overstates charging; no R counterpart): SF α = 0 break-even $1,531 ($500 = 33%), NYC $3,612 ($500 = 14%). See `vpp/analysis/program_a_python/REPORT.md`.

## Third version: Ian's own (Python side, Dec 14, commit d37aaae)
Ian computed Program A himself with Claude Code (`vpp/python/program_a.py`, results `vpp/results/python/20261214T224736Z_program_A/`), at the same time and without our Python-side numbers. Against the R side, for the 18 base-battery rows (market × α × discount rate, U = $500): **largest break-even difference 5.65e-06 USD, largest household-share difference 6.8e-10.** Two definitions differ, so those columns are not compared:
- monthly spread: Ian reports the sample standard deviation (n − 1), the R side the population one (n);
- payback at 3% and 7%: Ian reports a fractional year, the R side the first whole year-end.
