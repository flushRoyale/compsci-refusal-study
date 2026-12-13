# Master project brief for Claude Code (Dec 11, 2026; updated Dec 12 for SPEC v1.0)

Read this file first in every Claude Code (or Codex) session that works on Part 2. Then read `vpp/SPEC.md`. If anything here conflicts with `SPEC.md`, the spec wins for the math and this brief wins for process.

## 1. The project in five lines

- ECON 630-02 final project (pair: Jhon and Ian). Presentation **Tue Dec 15, 2026, 7–9 PM**, 5–10 minute slot. No separate paper deadline.
- **Overarching question:** how does AI change the cost of producing reliable economic research, and what human capital remains necessary?
- **Applied question (Part 2):** when does aggregating household solar and batteries (a virtual power plant, VPP) create economic value, and does it hold up when electricity markets turn extreme?
- **Part 1** (already built, read-only for you): *Beyond Refusal*, in `paper/`, `experiment/` and `project/DESIGN.md`.
- **The process is evidence.** How the work is done (time, tries, AI mistakes, human fixes) is data for the overarching question, so it is logged as carefully as the results.

## 2. Who does what

| Area | Owner | Reviewer |
|---|---|---|
| Research direction, integration, process evidence, website | Jhon | Ian |
| R implementation (`vpp/R/`) | Jhon | Ian |
| Risk layer and stress tests (SPEC §6) | Jhon | Ian |
| Energy assumptions, VPP spec review, data validation | Ian | Jhon |
| Python implementation (`vpp/python/`) | Ian | Jhon |
| Validation report (`vpp/VALIDATION.md`) | Ian | Jhon |

Humans set questions and assumptions, check results and judge the economics. AI agents do the mechanical work: code, data plumbing, tests, charts, documentation. A human approves every result before it enters the website, paper or slides.

## 3. Folder layout

```
vpp/
  BRIEF.md            this file
  SPEC.md             shared math spec (freeze as v1.0 after Ian's review)
  IAN_ASSIGNMENT.md   Ian's tasks
  VALIDATION.md       test results and R vs Python comparison (Ian)
  data/raw/           downloaded files, never edited; SOURCES.md lists URL, date, SHA-256
  data/clean/         produced by code only
  python/             Ian's implementation + pytest tests
  R/                  Jhon's implementation + testthat tests
  results/<lang>/<run_id>/   outputs in the format of SPEC §9
  compare/            the script that compares R and Python results (written after both exist)
  app/                interactive VPP page (later; reads results, never computes them live)
report/               process report + process_log.csv (update after every task)
```

## 4. Independence rule (most important)

The R and Python versions must be built independently, so that agreement means something:

- An agent working in `vpp/python/` must not open, read or search `vpp/R/`, and the reverse. Both work only from `SPEC.md`.
- **R results are off-limits too (added Dec 12).** Since Dec 12 the R model's real-price results are in the repo. Until the Python model passes its own tests and has produced its own results, the Python side must not open `vpp/R/`, `vpp/results/R/`, `REAL_PRICES_REPORT.md`, `report/real_prices_validation/` and `report/decisions/`. Seeing the R numbers first would let the Python model be tuned to match them, and then T7 proves nothing. The comparison (T7) is the first time the two sets of numbers meet.
- Do not copy test values from one implementation into the other. The expected values in tests come from the spec, hand calculations or analytical results.
- The comparison (`vpp/compare/`) is written only after both implementations pass their own tests (T1–T6, T11, T12) and have written their own results.
- If the spec is ambiguous, stop and ask the owner. Do not guess, and do not look at the other implementation to see what it did. Record the question and the answer in the SPEC change log.

## 5. Agent roles

These are logical roles, not simultaneous agents. Start with 2–3 parallel tasks per person.

| # | Role | Person | Output |
|---|---|---|---|
| 1 | Literature and assumptions check: verify each source in `project/PART2_DESIGN.md` exists and says what we claim | Jhon | `vpp/SOURCES_CHECK.md` |
| 2 | Data: CAISO (San Francisco, primary) and NYISO (NYC, comparison) archives; download, checksum, clean (done by Codex, Dec 11) | Jhon | `vpp/data/` |
| 3 | R model + risk layer | Jhon | `vpp/R/`, results |
| 4 | Website and documentation | Jhon | `vpp/app/`, `report/` |
| 5 | Python model | Ian | `vpp/python/`, results |
| 6 | Independent tests and validation | Ian | tests, `VALIDATION.md` |
| 7 | Energy-economics review of assumptions and results | Ian | comments in `SPEC.md` / `VALIDATION.md` |
| 8 | Results charts | Ian | `vpp/results/` figures |

An adversarial review step goes on top: a different model (e.g. Codex or ChatGPT reviewing Claude's code, or the reverse) reads one implementation against the spec and lists disagreements. Reviewers report; they do not fix.

## 6. Work order and checkpoints

1. **Fri Dec 11 – Sat Dec 12:** spec v0 → Ian reviews the [decide] items → `SPEC.md` v1.0 frozen Dec 12 ✓. This brief and Ian's assignment are agreed.
2. **Sat Dec 12:** data pipeline (agent 2). The R and Python models pass T1–T6 on small synthetic inputs (agents 3, 5, 6). *Checkpoint:* both pass T4 (two-period benchmark) before any real data is used.
3. **Sun Dec 13:** run S1–S4 on real prices. Comparison script, T7. Risk layer R1–R3 and stress tests (agent 3). *Checkpoint:* T1–T9 pass, then the method is frozen.
4. **Mon Dec 14:** charts, `app/`, website, paper sections, process analysis. Optional extras only if the checkpoint passed.
5. **Tue Dec 15:** clean run from raw data (T10), rehearsal, present.

Stopping rules (SPEC §8): fall back to a single battery if S4 fails by Sat night; use labelled synthetic prices if data blocks; drop all stretch work if the flagship is not validated by Mon.

## 7. Rules for every session

- **Never invent data, numbers or citations.** A missing value stays missing and is marked as a placeholder. Every number on the website, paper or slides must trace back to a file in `vpp/results/` from a logged run.
- **Tests before code.** Write the test from the spec (with its expected value worked out by hand or analytically), then the code.
- **Keep failures.** Failed tests, wrong AI outputs and dead ends stay in the log and in `VALIDATION.md`. Do not delete them to make the record look clean.
- **No look-ahead** in any strategy that plans on forecasts.
- **Wholesale ≠ household bills.** Never present modeled wholesale savings as household bill savings.
- **Privacy.** The repo is public. Never commit:
  - anything from `chatgpt/` or `private/`
  - raw screenshots
  - personal details or self-ratings of either researcher
  - employer or customer documents
  - API keys or tokens

  Review the staged diff before every commit. Commit and push only when the owner says yes.
- **Part 1 materials** (`paper/`, `experiment/`, `project/DESIGN.md`, `project/RULES.md`) are not edited for Part 2 work, except for links. Abliterated-model output is never reproduced.

## 8. Logging protocol (the process evidence)

After every task, append one row to `report/process_log.csv`. Use the same columns, with IDs continuing from the last row. **Exception: Codex logs to `report/process_log_codex.csv` (C-ids), and agents in a parallel build log to the file their brief names; the coordinating session merges those rows** (`project/PARALLEL_BUILDS.md`). Git is read-only for agents (same file, §1).

```
id,date,time,time_source,actor,tool,step,output,ai_mistake_caught,notes
```

- `time`: the start time, from the clock. For a task with a known start and end, put `start–end` in `notes`, plus active human minutes if the person tracked them. Leave a time blank if it was not recorded; never estimate it afterwards.
- `actor`: Jhon, Ian, or the agent/model (e.g. "Claude Code", "Codex", "ChatGPT").
- `ai_mistake_caught`: "yes" plus a short description in `notes` when an AI output was wrong and a test or a human caught it.
- Parallel agent time is not calendar time. Log each agent's run separately.
- When a decision is made, add it to the decision log in `report/index.html` (D-numbers continue from D12).

Screenshots of decisions and agent runs go to the owner's local `chatgpt/process_screenshots/`, never into the repo. The report shows redrawn versions.

## 9. Definition of done for Part 2

- `SPEC.md` v1.0 frozen and dated.
- R and Python both pass T1–T6 on their own; T7 agreement on S1–S4; T8–T10 pass.
- `VALIDATION.md` lists every test, every discrepancy found and how it was resolved.
- Results for S1–S4 and R1–R3 under stress, with charts, in `vpp/results/`.
- `report/index.html` results slides filled from real runs only; the productivity chart is drawn from `process_log.csv`.
- Both researchers can explain every result and every assumption without notes.

## 10. Open items to settle before coding

All settled on Dec 12 (SPEC v1.0 change log): export price q (VPP at wholesale, households at min(α·p, p), no export when unpaid), coupling mechanism (market access through the minimum bid; λ secondary), study months, cross-language tolerance, r_high = 0.40. Ian is a collaborator on this repo and uses Claude Code.

Still to source before slides: B_min = 100 kW (CAISO) and the $500 sign-up payment.
