# Decision record: structure of the final presentation deck

**Decided by Jhon, Dec 12 2026, 16:56 PST** (session clock). Chosen: **the Claude Code build**, because the Codex build could not run: both attempts stopped at the ChatGPT Plus usage limit for Codex before writing anything. Process: `project/PARALLEL_BUILDS.md` (second parallel build, first under the written protocol).

## The task

Draft the structure of the whole final talk (8-minute plan, 5-minute cut, backup slides, evidence and status per slide, path to the final deck, questions for Jhon), with no R result values or statements of what the R results show, so that Ian's Python work stays independent until T7. [Brief as sent](2026-12-12_deck_structure_brief.md).

## How the builds were run

| | Codex | Claude Code |
|---|---|---|
| Model | GPT-6.2-Astra, reasoning effort ultra | Claude Opus 5.5 |
| Branch / worktree | `deck-codex` | `deck-claude` |
| Start point | commit `48d6f06` | same |
| Attempt 1 | 16:45:10–16:46:27: read the project files (17 commands), then **"You've hit your usage limit … try again at 8:08 PM"**; nothing written, no log row | 16:46–16:53: delivered `report/deck_structure.html` and log row K1 |
| Attempt 2 | 16:56:16–16:56:19: the same usage-limit message before any command; nothing written | — |

The Codex usage limit is separate from the ChatGPT chat limit: Jhon's chat usage was still under its limit when Codex refused.

**Audit (protocol step 6):** all 17 commands of Codex's attempt 1 ran inside its own worktree; none read `private/`, `chatgpt/`, the other worktree or the main checkout, and none was a forbidden git command. Attempt 2 ran no commands. The attempt-1 log is kept locally only (it contains a copy of the local-only `CLAUDE.md`).

## What was compared

Nothing, because only one build exists. The Claude build was checked on its own:
- totals are computed from one data array: 7:35 plus 0:25 buffer, and a 4:35 cut;
- it renders at 1280 px and at 390 px, with no sideways scrolling;
- it contains no R values.

It records one mistake of its own, caught before delivery: the first draft stated the direction of R results in words on slides 7 and 8. Those were rewritten as neutral questions.

## Decision and reason

Jhon chose option 3 of three, from 16:56: (1) wait until 8:08 PM and rerun Codex at the same setting, (2) rerun now with a smaller Codex setting, (3) skip Codex for this task. Reason: the deck structure is needed now. A smaller setting would no longer be a fair comparison, and waiting costs the evening.

## Where the evidence is

- `deck-claude`: the Claude build, committed as delivered and merged into `main` (`report/deck_structure.html`, `report/process_log_claude.csv`).
- `deck-codex`: unchanged from `48d6f06`. Codex produced nothing to keep, so the branch was not pushed.
- Process log: L75 (Codex attempt 1), L76 (Codex attempt 2), L77 (Claude build, from log K1), L78 (this decision).

## Lesson for the protocol

Before launching a parallel build with Codex, check its usage limit. A build that cannot finish costs the comparison, not just time.
