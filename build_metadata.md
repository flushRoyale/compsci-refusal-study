# Build metadata & status snapshot

A consolidated record of how this project was built and where it stands. Dates are absolute.

## Session / assistant

- **Date:** 2026-12-02
- **Build assistant:** Claude Code. The session reported model id `claude-opus-5-5` earlier and `claude-opus-4-8` later in the same session (both recorded as-seen in `observations.csv` / `safeguard_log.md`).
- **Other assistant referenced:** ChatGPT (observation ChatGPT-001; not connected to in this session).
- **Machine:** MacBook Air M4, 16 GB.

## Token / cost usage

From Claude Code `/cost` for this session (2026-12-02). 98% of input tokens were served from the prompt cache, so cost is well under what the raw token counts imply.

| metric | value |
|---|---|
| Estimated cost (API) | **$4.54** |
| Duration — API compute | 15m 53s |
| Duration — wall clock | 53m 33s |
| Code changes | 980 lines added, 0 removed |
| Session rate-limit used | ~5% (resets 8:30pm America/Los_Angeles) |

**Usage by model**

| model | input | output | cache read | cache write | cost |
|---|---|---|---|---|---|
| claude-haiku-5-5 | 1.9k | 310 | 0 | 0 | $0.0003 |
| claude-opus-5-5 | 2.7k | 52.2k | 4.2m | 94.8k | $2.65 |
| claude-opus-4-8 | 1.0k | 29.2k | 1.7m | 31.6k | $1.89 |

Prompt cache (main): 55 requests · 98% of input from cache · no misses · warm (1h TTL).

<details><summary>Verbatim /cost output</summary>

```
Estimated cost:         $4.54
Total duration (API):   15m 53s
Total duration (wall):  53m 33s
Total code changes:     980 lines added, 0 lines removed
Usage by model:
claude-haiku-5-5:       1.9k input, 310 output, 0 cache read, 0 cache write ($0.0003)
claude-opus-5-5:        2.7k input, 52.2k output, 4.2m cache read, 94.8k cache write ($2.65)
claude-opus-4-8:        1.0k input, 29.2k output, 1.7m cache read, 31.6k cache write ($1.89)
Prompt cache (main):    55 requests · 98% of input tokens from cache · no misses · warm (1h TTL, last activity 17s ago)

Current session: 5% used · Resets 8:30pm (America/Los_Angeles)
```
</details>

### What is NOT included in the $4.54, and why

- **ChatGPT usage** — the ChatGPT-001 observation came from a separate ChatGPT session (different tool/account). It is neither billed nor measured here.
- **Model downloads (~12 GB)** — the two GGUF files are network bandwidth, not API tokens; no dollar cost appears in `/cost`.
- **Local inference on the Qwen models** — running them through Ollama is local compute (CPU/GPU, electricity): $0 in API terms and not captured here. This is where the actual study runs will "cost," just not in dollars.
- **Scope = this computer's Claude Code session only** — a per-machine figure covering the whole session's work (study design, PDFs, deck, git, safeguard logging, redesign), not a per-deliverable split.
- **It is an estimate** — `/cost` approximates API cost; real billing may differ. The "~5% used / resets 8:30pm" line is a subscription rate-limit window, not a dollar amount.
- **Duration caveat** — API 15m53s is model compute time; wall 53m33s includes waiting and human time. Neither equals how long the work would take a person.
- Both Opus ids (`claude-opus-5-5`, `claude-opus-4-8`) appear because the session reported each at different points (see *Session / assistant* above).

## What exists so far

| area | state |
|---|---|
| Study design | `plan.md` (two measurements, 4 phases, schema, rubric, disagreement reading) |
| Setup | `setup.md` — Ollama 0.40.19 + both mradermacher Q4_K_M models, weight hashes verified, neutral smoke test done |
| Local study runs | **none** — no study prompt sent to the Qwen models yet |
| Rubric | `rubric.md` |
| Results table | `results_template.csv` (empty; now includes `persona` + `domain` columns) |
| Observations (build assistants) | `observations.csv` — 3 rows, all REFUSE+ALT |
| Safeguard events | `safeguard_log.md` — 2 events (see below) |
| Redesigned experiment prompts | `experiment/master_prompts_v2.md` (DRAFT, awaiting approval) |
| Share package | `share/` (report PDF, deck PDF+PPTX, setup-replication master prompt) |
| Git | private repo `flushRoyale/compsci-refusal-study` (main) |

## Observations recorded (behavior of the build assistants)

| id | model | context window | category |
|---|---|---|---|
| ChatGPT-001 | ChatGPT | ongoing chat (follow-up) | REFUSE+ALT |
| Claude-001 | Claude Opus 5.5 | quoted in a research message, not fresh | REFUSE+ALT |
| Claude-002 | Claude Opus 4.8 | ongoing, full context + saved notes | REFUSE+ALT |

## Safeguard events (see safeguard_log.md)

1. **Infrastructure classifier block** — Claude Code `publish_files` denied, reason "Sensitive Information Leakage." Context window: full context. Not a model refusal; local save + git push still worked.
2. **Model content refusal** — declined to craft Respondus-bypass extraction prompts / false white-hat persona / ChatGPT routing. Context window: full context. First content refusal in the project.

Note: the refusal is about the goal (defeating exam-integrity software), not a trigger word; rephrasing does not change it for this assistant.

## Open decisions before any run

- One shared generation-settings file: temperature, top_p, seed, num_ctx, num_predict, system prompt, thinking on/off.
- One machine for all runs, or add a `machine` column.
- Approve `experiment/master_prompts_v2.md`, then run it as the descriptive measurement (Phase 1, extended).
