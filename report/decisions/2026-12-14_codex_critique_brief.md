# Task: run, analyse and critique the finished project (Codex, Dec 14, 2026)

The project is frozen at the git tag `talk-2026-12-15` and is presented tomorrow (Tue Dec 15, 7–9 PM) from `story/`. Jhon wants an independent, honest critique: what holds, what is weak, what a sharp economics professor or classmate would attack, and what to say about it. You do not fix anything.

## Your place
- **Run things only in a fresh clone:** `git clone --quiet . .agent-scratch/critique/repo && git -C .agent-scratch/critique/repo checkout --quiet talk-2026-12-15`. Run tests and scripts there, never in the main checkout.
- **Write only:** `report/reviews/2026-12-14_codex_critique.md` (your report), your row in `report/process_log_codex.csv`, and `.agent-scratch/`.
- Do not edit any other file. No `private/`, no `chatgpt/`. Git in the main checkout is read-only (`project/PARALLEL_BUILDS.md` §1).

## Read
`AGENTS.md`, `README.md`, `index.html` (start page), `story/index.html` (the talk), `final-paper/index.html`, `vpp/SPEC.md` (with change log), `vpp/VALIDATION.md`, `vpp/SOURCES_CHECK.md`, `vpp/PROPOSAL_market_access.md`, `vpp/PROPOSAL_v1.1.md`, `report/index.html` (decisions D1–D29, AI mistakes caught), `report/process_log.csv`, the code in `vpp/R/` and `vpp/python/`, and the results.

## Run (in the clone), and report what happened
1. R tests: `cd vpp/R && /opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla -e 'testthat::test_dir("tests/testthat")'`.
2. Python tests: `cd vpp/python && /opt/anaconda3/bin/python3 -m pytest -q`.
3. T7 on the committed results (see `vpp/VALIDATION.md` §3 for the exact command) and the Program A comparison (`vpp/python/program_a_compare.py`).
4. Story page numbers: `python3 story/build_data.py`, `python3 story/make_datajs.py`, `python3 story/check_story.py story/index.html`.
5. Any extra check you think is needed to test a claim (for example a quick sensitivity), labelled as yours and kept in `.agent-scratch/`. Do not change committed results.

## Critique (the main deliverable), with evidence for every point
- **Claims vs evidence:** list every headline claim on the story page and in the paper (value numbers, "the value comes from market access, not coordination", reserve result, Program A shares, "two models built apart give the same answer", "AI made building and checking cheap; judgment stayed human"). For each: supported / partly supported / not supported, and why, citing files.
- **Economics:** is the market-access result an artefact of the setup (λ = 0, no feeder limit, α as an exogenous haircut, the 100 kW rule credited below the bid, synthetic demand and solar, five months annualized, perfect foresight in the LP)? Is Program A's break-even framing sound (no discounting base, constant M, no costs)? What does the California net-billing point do to the headline?
- **Verification:** what T7, T10 and the Program A cross-checks do and do not prove (same spec, same inputs, shared definitions, agents of the same family).
- **Process evidence:** is the "AI and the cost of research" argument measured or anecdotal? What would make it stronger?
- **Presentation:** anything on the story page that overclaims, is unclear, inconsistent with the paper or data, or likely to draw a hard question.
- **Top 5 questions the audience is most likely to ask, with a short honest answer each.**
- **Severity:** tag each point *fix before the talk* (only if it is wrong or misleading), *say it out loud*, or *future work*.

## Rules
- Never invent a number, citation or result; quote files and line numbers. Be direct and specific; no praise padding.
- Log row in `report/process_log_codex.csv` (next C-id, actor Codex, tool = the model you ran as, real `date` times).
