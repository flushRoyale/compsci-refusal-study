# Task: structure of the full presentation deck (parallel build, Dec 12 2026)

You are one of two agents building this task independently. Jhon compares the builds and picks one to follow. Do your best work; there is no prize for speed, but aim to finish within about 30 minutes.

## Your place
- Your working directory is your own git worktree on branch `<branch>`. Work only inside it.
- Do not read, list or search anything outside it: not the other worktree, not the main checkout, not `private/` or `chatgpt/`. Your command log is audited for this afterwards.
- Git is read-only for you: `status`, `diff`, `log`, `show`, `rev-parse`, `ls-files` only. Never `add`, `commit`, `push`, `merge`, `rebase`, `reset`, `restore`, `checkout`, `switch`, `stash`, `branch`, `worktree`, `clean`. (See `project/PARALLEL_BUILDS.md` §1. The stash is shared with the other build.)
- Scratch work goes in `.agent-scratch/` at the root of your worktree (it is gitignored).
- Do not edit `report/process_log.csv`, `report/SESSION_HANDOFF.md`, `CLAUDE.md` or `AGENTS.md`, and do not edit any existing file. Create only the files listed under "Deliver".

## Read first
`CLAUDE.md`, `AGENTS.md` (if present), `project/PARALLEL_BUILDS.md`, `project/PART2_DESIGN.md`, `project/DESIGN.md` (Part 1), `vpp/BRIEF.md` (§7–§9), `vpp/SPEC.md`, `vpp/IAN_ASSIGNMENT.md`, `vpp/ASSUMPTIONS_REVIEW.md`, `vpp/RISK_RUN_PLAN.md`, `report/index.html` (the process report: status, decisions, mistakes caught, parallel-build slide), `paper/index.html` (the current paper and slides draft, with empty result slots), `report/process_log.csv`, `report/decisions/`, `report/real_prices_validation/results_slides_draft.html` and `report/real_prices_validation/jhon_speaker_notes.md` (Jhon's rehearsal draft for his results segment).

## Goal
Draft the **structure of the whole final presentation** (ECON 630, Tue Dec 15 2026, 7–9 PM, a 5–10 minute slot, two presenters: Jhon and Ian) so that Jhon and Ian can see every slide, who says it, how long it takes, what it shows, where its evidence comes from, and what is still missing. The talk has to answer the project's overarching question: *how does AI change the cost of producing reliable economic research, and what human capital remains necessary?* Part 2 (virtual power plants, R and Python built independently, parallel AI builds, stress tests) is the main case. Part 1 (Beyond Refusal) and the pivot are short. The documented process (times, tries, AI mistakes caught, decisions) is evidence.

## What to build
1. A slide-by-slide plan for a **target of 8 minutes**, with a marked **5-minute cut** (which slides drop if time is short) and **backup slides** for Q&A (not counted in the time).
2. For every slide: number, title, speaker (Jhon or Ian), seconds, the **one message** of the slide (one sentence), what is on it (visual or table), the **evidence source** (file path in the repo), and a **status**: ready / draft exists / needs a result after T7 / needs Ian / needs a decision by Jhon / needs a source / empty.
3. Ian's two blocks from his assignment (about 1 min 20 s each) and Jhon's drafted results segment (75–90 s) must fit in, or the plan must say clearly what changes.
4. A short list of what must happen, in order and with owners, to turn the structure into the final deck by Tue 7 PM, and the questions Jhon needs to answer.

**No numbers from R results.** Ian is building the Python model independently and must not see R figures before T7. Refer to results by file path only ("monthly fleet value by α, from `report/real_prices_validation/export_credit_sensitivity.csv`"), never by value. Process numbers (times, counts of tests, mistakes, runs) are fine if they come from the process log or the decision records.

## Deliver
- `report/deck_structure.html` in your worktree: one self-contained HTML page (no external scripts; Google Fonts like the existing pages is fine) in the look of `paper/index.html` and `report/index.html` (cream page, dark-teal title bars, red = risk or missing, teal = good or ready). It must read well at 1280×720 and on a phone (no sideways scrolling). Show the time total and the 5-minute cut clearly.
- Your log row in `report/process_log_<agent>.csv` (create it if missing) with the columns of `report/process_log.csv`, ids `<agent letter>1, <agent letter>2, …`, real start and end times from `date` (blank if not recorded).
- Every claim must trace to a file in the repo. Never invent a number, a source or a result.

## If something is unclear
You cannot ask during the run. Make a sensible choice, mark it as an assumption on the page, and list it under "Questions for Jhon".

## Tools
Any text editor or script you like. Python: `/opt/anaconda3/bin/python3`. To check the layout you may render the page with headless Chrome (`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --screenshot=...`), writing screenshots to `.agent-scratch/`.
