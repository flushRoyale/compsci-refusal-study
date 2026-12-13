# Decision record: which build connects the R model to real prices

**Decided by Jhon, Dec 12 2026, between 15:40 and 15:48 PST (exact time not recorded).** Chosen: **the Codex build** (GPT-6.2-Astra, reasoning effort "ultra"), plus three additions from the Claude Code build. Process: `project/PARALLEL_BUILDS.md`.

## The task

Handoff step 4: add real San Francisco (CAISO) and NYC (NYISO) day-ahead prices to `vpp/R/run.R`, with tests, and run all SPEC v1.0 scenarios on the ten market-months. [Brief as sent](2026-12-12_real_prices_brief.md).

## How the two builds were run

| | Codex | Claude Code |
|---|---|---|
| Model | GPT-6.2-Astra, reasoning effort ultra (the most capable model in the Codex catalog, at its highest setting) | Claude Opus 5.5 |
| Branch | `prices-codex` | `prices-claude` |
| Start point | commit `abc7e62` (SPEC v1.0) | same |
| Isolation | own git worktree; sandbox could write only inside it; no network | own git worktree |
| Brief | identical text | identical text |
| Time | 15:26:24–15:40:02 (13.6 min, about 120k tokens) | 15:26–15:34 (about 8 min) |

Neither saw the other's code before both were finished. Codex's full command log was searched afterwards for any path outside its worktree, for `private/` and `chatgpt/`, and for git commands that change anything: none found. The Claude build was written by the same agent that later compared the two, so the comparison below sticks to facts that can be checked, and Jhon made the decision.

## What was compared

1. **Correctness.** Do all tests pass? Do the two builds give the same numbers? *Both pass; the numbers agree within 1.1e-16 across all ten runs: 490 summary and value numbers plus every hourly dispatch value.* ([comparison](../real_prices_validation/cross_build_comparison.log)) So the choice does not change any result.
2. **Can the tests fail?** *Codex:* kept logs of the new tests failing before the code existed, then passing. *Claude:* broke the code 7 ways in a scratch copy; all caught. After the decision the same check on Codex's tests (8 breaks) caught every one ([log](../real_prices_validation/mutation_check.log)).
3. **Reproducibility (T10).** *Codex:* rebuilt every price file from the raw downloads (byte-identical), then reran all ten market-months: every output identical. *Claude:* reran SF April only (identical).
4. **Provenance.** *Codex:* SHA-256 of each price file **and of the R code used**; the run exits with an error if any check fails. *Claude:* price-file hash and an "uncommitted changes" flag.
5. **Spec problems found.** *Codex:* a real error in SPEC §8 T5 (the closed-form S2 cost is wrong in negative-price hours), and that the cycling count is in household-hours. *Claude:* negative-price cycling is unrealistic (it buys about 5.5× demand and burns energy), the headline value depends heavily on α, and the same cycling-unit question.
6. **Mistakes.** *Codex:* repeated run-id suffix (not noticed); a precision issue in its own first batch (found and fixed). *Claude:* the same run-id bug (found and fixed).
7. **Simplicity and footprint.** *Claude:* simpler code. *Codex:* a more involved decimal parser, plus a 152 KB validation folder of logs. Both put the ten runs in `vpp/results/R/`.
8. **Separation rules kept.** Both yes.

## Decision and reason

Codex's build, because its verification is stronger (red → green test trail, rebuild from raw data for all ten months, code hashes, failing exit status) and it caught a real spec error. The Claude build's economic findings and its run-id fix are added on top, so nothing useful is lost.

**Added after the decision** (separate commit on `prices-codex`, written up in `REAL_PRICES_REPORT.md`, "Additions after review"):

1. the run-id fix;
2. the mutation check on Codex's tests;
3. the Claude build's findings (negative-price behaviour, the dependence on α, annualizing, confirmation of the T5 error) and the cross-build comparison.

## Where the evidence is

- `prices-codex`: commit 1 is the build **exactly as Codex delivered it** (the code hashes in every `run.json` match it); commit 2 holds the additions. Merged into `main`.
- `prices-claude`: the losing build, **committed as delivered and never merged**, kept as evidence. Its report is `REAL_PRICES_REPORT.md` on that branch.
- Process log: L58 (Codex build), L59 (Claude build), L60 (this decision), L61 (additions), L62 (a separate Codex session's note on the comparison, written into `main` during the build), L63 (agent rules and protocol: `project/PARALLEL_BUILDS.md`).

## Open after this decision

- SPEC v1.0.1 for the T5 formula (needs Jhon's OK).
- Q8 (negative-price cycling and imports) and Q10 (α for the headline): Jhon and Ian.
- Sources for B_min = 100 kW, the $500 sign-up payment and the Powerwall 3 capacity.
