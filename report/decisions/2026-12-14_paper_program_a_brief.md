# Task: add Program A (and final status) to the paper (Codex, Dec 14, 2026)

The paper `final-paper/index.html` was written this morning. Since then: T7 passed (110/110), Program A (an upfront incentive) was computed and checked three ways, and we present from the story page (decision D29). Update the paper so it is final. Jhon reviews before anything is committed.

## Your place
- **Write only:** `final-paper/index.html`, `final-paper/numbers.py`, `final-paper/numbers.csv`, `final-paper/REPORT.md`, your row in `report/process_log_codex.csv`, `.agent-scratch/`.
- Do not edit anything else (Claude Code is editing `report/index.html` and `README.md` now). No `private/`, no `chatgpt/`. Git read-only.

## Read first
`AGENTS.md`; `final-paper/REPORT.md` and `final-paper/numbers.py` (your earlier work); `vpp/PROPOSAL_market_access.md` (Ian; Programs A and B); `vpp/VALIDATION.md` (T7 and "Program A"; the project **cites Ian's Python Program A**); Ian's results `vpp/results/python/20261214T230158Z_program_A/program_a_summary.csv` (rows with battery "base 10 kWh / 5 kW"); `vpp/analysis/program_a_crosscheck.md`; the story page `story/index.html`, section "The next question: who gets the value?", for the wording the talk uses.

## What to change
1. **New section "Who gets the value? Program A"** after the results section: the aggregator pays a home an upfront U once (base $500, the Sunrun / Ava Resilient Home example) and keeps ten years of value; break-even upfront payment U* (undiscounted, 3%, 7%, labelled as our assumptions), household share of $500, simple payback, the worst-month decade (whether it still covers $500, also at 7%), for SF and NYC at α = 0 (and α = 0.5 in one sentence: discounting erases the cushion in SF). Program B (pay only in grid emergencies, PG&E ELRP $2/kWh) as next work in two sentences. Credit: computed by Ian in Python; checked against an independent R-side computation (144/144 grid rows, 48/48 risk values).
2. **Make it final:** the results heading "Preliminary results" → a plain heading; anything still saying preliminary or pending → final wording (T7 passed 110/110). Add one sentence that the talk is presented from the story page (`../story/`).
3. **Numbers:** extend `numbers.py` to read Ian's Program A summary CSV and add every new number to `numbers.csv` (name, value, unit, source, how computed). Rerun your HTML number check; report it in REPORT.md. Never invent a number or citation.
4. Keep the look and the existing sections; plain short sentences; the page must still work at phone width.

## Deliver
Updated files, a short "Dec 14 update" section in REPORT.md (what changed, checks, questions), and your C-row with real `date` times.
