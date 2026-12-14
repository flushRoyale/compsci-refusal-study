# Task: the final project paper (Codex, Dec 14, 2026)

You are writing the short paper for our ECON 630-02 final project. The talk is **Tue Dec 15, 7–9 PM**. There is no paper deadline and any format is accepted, so this paper is the written companion to the talk: what we asked, what we built, what we found, and what the process shows about AI and research. Jhon (coordinator) reviews it before anything is committed.

## Your place
- You work in the main checkout. **Write only these paths:**
  - `final-paper/` (new folder: the paper and its number script)
  - `report/process_log_codex.csv` (append your rows)
  - `.agent-scratch/` (gitignored scratch)
- Do **not** edit anything else: not `deck/`, `paper/` (Part 1 draft, read-only), `report/index.html`, `report/process_log.csv`, `vpp/`, `README.md`, `pivot/`, `CLAUDE.md`, `AGENTS.md`. Claude Code is editing `deck/index.html` at the same time.
- Do not open `private/` or `chatgpt/`.
- Git is read-only for you (`project/PARALLEL_BUILDS.md` §1): `status`, `diff`, `log`, `show`, `rev-parse`, `ls-files` only. No `add`, `commit`, `push` or anything else.

## Read first
1. `AGENTS.md`, `CLAUDE.md`, `project/RULES.md`: binding rules.
2. `README.md`: the project in one page (status Dec 14).
3. `report/index.html`: the process report (decisions D1–D28, AI mistakes caught, timeline, the pivot). `report/process_log.csv` and `report/process_log_codex.csv`: every step with real times.
4. Part 1: `project/DESIGN.md`, `paper/index.html` (Part 1 draft; read only).
5. Part 2 design and math: `project/PART2_DESIGN.md`, `vpp/SPEC.md` (v1.0.1 and its change log), `vpp/BRIEF.md`.
6. Verification: `vpp/VALIDATION.md`, `REAL_PRICES_REPORT.md`, `report/decisions/2026-12-12_real_prices_build.md`, `project/PARALLEL_BUILDS.md`.
7. Sources and caveats: `vpp/SOURCES_CHECK.md`, `vpp/PROPOSAL_v1.1.md` (Ian's California net-billing proposal, deferred to backup, decision D25).
8. The talk: `deck/index.html` (press P for notes), `report/deck_structure.html`, `report/real_prices_validation/jhon_speaker_notes.md` (Jhon's agreed wording for the results).
9. Results (the only source of numbers):
   - `vpp/results/R/*_py-profiles-1_a{0,0.5,1}_{sf,nyc}_2026-{04,06,07,08,10}/` (`summary.csv`, `value.csv`, `run.json`): R on the shared households.
   - `vpp/results/R/risk_py-profiles-1_sf_2026-04/` and `risk_py-profiles-1_nyc_2026-07/`: reserve stress test (20% vs 40%) on the shared households.
   - `vpp/results/python/20261213T090325Z_*`: Ian's Python runs on the same households.

## Goal
A clear, honest paper of about 2,500–3,500 words that a classmate can read in 15 minutes. Overarching question: **how does AI change the cost of producing reliable economic research, and what human capital is still needed?** The VPP study (Part 2) is the case; the documented process is the evidence.

## What to build
1. `final-paper/numbers.py` (run with `/opt/anaconda3/bin/python3`): reads the result files above and writes `final-paper/numbers.csv` (one row per number used in the paper: name, value, unit, source file(s), how computed). Include at least:
   - mean annualized value per household per year (`value_per_household_year`, β = 0) over the five months, per market and α, from the R runs; and the same from the Python runs (`value.csv`), with the largest absolute R − Python difference;
   - the monthly values behind those means;
   - $500 sign-up payback at α = 0 (500 ÷ the mean value);
   - reserve test at multiplier 1: mean and worst daily cost (SF April), mean and worst daily net revenue (NYC July), for R1 (20%) and R2 (40%).
2. `final-paper/index.html`: one self-contained page (inline CSS, no external scripts). Use the look of `deck/index.html` and `report/index.html`: cream page, teal headings, red for risks or caveats. Readable at 1280 px and at phone width, with no sideways scroll. Suggested sections:
   1. Title, authors (Jhon Castro and Ian), course, date, and a "Draft, Dec 14: results preliminary until the R vs Python test (T7) passes" banner.
   2. Abstract (≤ 150 words).
   3. The question and why it matters (AI and the cost of research; Becker-style framing only if the sources support it).
   4. Part 1 in brief: Beyond Refusal, what was built, and that only a pilot ran (n = 1, settings not frozen).
   5. The pivot (Dec 11) as evidence: how fast direction changed and what it cost.
   6. Part 2 design: question, scenarios S1–S4 and S4n, the LP, markets (SF primary, NYC comparison), real 2026 day-ahead prices, simulated households (`py-profiles-1`), the 100 kW minimum bid, α and β.
   7. How we made it reliable: frozen spec, tests T1–T12 (as far as the files show), two independent builds (R by Jhon with agents, Python by Ian, independence rule), the parallel agent build (Codex vs Claude Code), exact reruns.
   8. Results: (a) value comes from market access (table by α and market); (b) more reserve raises average cost and barely protects the worst day. Wholesale values for simulated households, not bills.
   9. Caveats: California net billing already pays more than wholesale for exports (Ian's finding; v1.1 as next work); NYISO's 10 kW-per-device rule; same-hour cycling at negative prices (≤ 3% of value, decision D23); synthetic demand and solar; five months annualized; resource adequacy left out; private vs social value.
   10. Where human judgment mattered: the AI mistakes caught (process report), and Ian's domain catch. What AI made cheap and what stayed human.
   11. Conclusion: one paragraph that answers the overarching question from the evidence.
   12. Sources: only ones already cited in the repo (`vpp/SOURCES_CHECK.md`, `report/index.html` Sources). Do not add new citations.
3. `final-paper/REPORT.md`: what you built, every number with its source row in `numbers.csv`, anything surprising, questions for Jhon (list them; do not resolve them), and your own mistakes caught.

## Rules for the content
- **Never invent a number, citation, date or quote.** Every number in the paper must appear in `numbers.csv` or be copied from a named repo file (say which in REPORT.md). If a value is missing, write a visible placeholder (for example "[T7 result: pending]").
- **T7 is not done.** Do not write that the two models "agree" or "were validated against each other". You may write that R and Python, built separately, produce the same headline numbers on the same inputs to the dollar *if* your script shows it, and that the formal test on total cost is pending.
- Plain English, short sentences, active voice. Explain jargon (LP, VPP, α) once in simple words. No hype.
- Credit honestly: Ian built the Python model, checked sources, decided Q8 and found the net-billing issue; Jhon led direction, the R model and the agent process. Agents are named as tools with dates.
- No personal details beyond the two names, no student IDs or emails, no content from `private/` or `chatgpt/`, no AI attribution lines.

## Tests (before writing the prose)
- Run `numbers.py` and check by hand that the SF α = 0 mean equals the average of its five monthly values, and that the α = 1 values are 0.
- After writing, check every number in `index.html` against `numbers.csv` (a small check script in `.agent-scratch/` is fine). Report the result in REPORT.md.

## Deliver
- `final-paper/index.html`, `final-paper/numbers.py`, `final-paper/numbers.csv`, `final-paper/REPORT.md`.
- Your rows in `report/process_log_codex.csv`, continuing from the last C-id, `actor` = Codex, `tool` = the model you ran as, real times from `date`.

## If something is unclear
You cannot ask. Follow the files, list the question in REPORT.md under "Questions for Jhon", and carry on.

## Tools
`/opt/anaconda3/bin/python3` (pandas available). No network needed. No installs.
