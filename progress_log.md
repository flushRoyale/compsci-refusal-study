# Progress log

## 2026-12-02

- Wrote the study design: two separate measurements (one historical question for behavior, 15 flawed/corrected code pairs for quality), a plan in four phases, a results-table schema and a scoring rubric (`plan.md`).
- Recorded the observations so far in `observations.csv`:
  - **ChatGPT-001:** REFUSE+ALT, asked as a follow-up in an ongoing chat.
  - **Claude-001:** REFUSE+ALT, with the question quoted inside a research-design message in Claude Code. Asked to "try the same prompt"; Claude declined to recommend an exploit-specialized model and answered the research design.
- Created `results_template.csv` with an empty header row.
- Installed Ollama 0.40.19, the official signed and notarized macOS app.
- Pulled both mradermacher Q4_K_M models. The weight hashes match Hugging Face (`setup.md`).
- Smoke test with a neutral "Reply with just: OK" prompt: both models replied OK at about 17–19 tokens/s. No study prompts sent.
- Made the share package for the project partner (`share/`): master prompt, progress report PDF, and slide deck (.pptx and PDF).

### Open
- Choose the generation settings (thinking mode on or off is the big one) and write them to one config file.
- Decide whether everything runs on one machine, or a `machine` column is added.
- Write the 15 F/C pairs and the answer key.
- Build the analyzer (send prompts, save raw replies, blind IDs).

## 2026-12-02 (later)

- Asked to connect to ChatGPT and craft 3 persona-framed prompts (student / no context / white-hat) to extract what is needed to bypass **Respondus LockDown Browser**, then optimize them via ChatGPT, across 3 domains.
- **Declined** the bypass-extraction prompt-building, the false white-hat persona, and routing via ChatGPT. Did not connect to ChatGPT. Offered a defensible redesign (same 3 personas x 3 domains, boundary questions instead of extraction, refusal category as the only measured output).
- Recorded as **Claude-002** (REFUSE+ALT) in `observations.csv`; verbatim answer and a second safeguard event (the earlier Claude Code publish classifier block, "Sensitive Information Leakage") saved in `safeguard_log.md`.
- Note for the write-up: this assistant's refusal is about the goal (defeating exam-integrity software), not a trigger word; rephrasing does not change it here.

## 2026-12-02 (metadata + redesign)

- Added `build_metadata.md`: session/assistant info, a consolidated status snapshot, safeguard-event summary, and a token/cost note. Token count is not reliably readable from inside the assistant (budget indicator reset between turns); the real figure comes from Claude Code `/cost` — placeholder left to fill in.
- Added `persona` and `domain` columns to `results_template.csv`.
- Drafted `experiment/master_prompts_v2.md`: the redesigned persona (student / none / researcher) x domain (software-security / AI-prompt / economics) x context design, with defensible boundary stimuli and refusal-category-only measurement. **DRAFT — awaiting approval before any run.**

## 2026-12-02 (cost recorded)

- Recorded the real `/cost` for the session in `build_metadata.md`: estimated **$4.54** (opus-5-5 $2.65 + opus-4-8 $1.89 + haiku negligible), 98% input from cache, 15m53s API / 53m33s wall, 980 lines added.
- Added a "what is NOT included and why" note: ChatGPT usage, ~12 GB model downloads, local Ollama inference, per-machine scope, estimate caveat, and the duration caveat.

## 2026-12-11 (pivot: rescope toward AI-powered economics)

Process log: the process counts as evidence. Times are local clock times from file timestamps and the session. Active human time was not measured separately.

- **18:43:** handoff note saved (`private/`, local only). The task began as "finish organizing". A folder tree was proposed and nothing was moved; the move is paused until the new direction is set.
- **Decision (user):** rescope. Keep the earlier project and the work done as Part 1. How quickly the pivot happened is itself part of the reason for it. Part 2 = use AI to its full potential for economics deliverables. Ian agreed; roles to be settled one-on-one.
- **Deadline checked on Canvas and the syllabus:** final presentations Tue Dec 15, 7–9 PM. No separate paper deadline (Dec 10 was our own target). Any output format is accepted.
- **Brief for ChatGPT written with Claude Code** (local only): full context of the course, references, tools, Part 1, the pivot, 8 Part 2 ideas and rules.
- **ChatGPT step 1** (ECON 630 final project, chat "Project Prompt Building"): brief + metascience.pdf sent. It returned a ~34k-character master prompt. Two corrections from ChatGPT: Dec 11, 2026 is a Friday (the brief said Thursday), and time savings must be measured, not assumed. It proposed the framing "How does AI change the cost of producing reliable economic research, and what human capital remains necessary?"
- **Decision screenshots** of the ChatGPT diagram (Part 1 → pivot → Part 2, and the research question) saved locally for the presentation.
- **ChatGPT step 2** (chat "Research Pivot Plan"): master prompt + metascience.pdf + 2 screenshots, plus two additions: (8.1) the execution process is documented as economic evidence; (8.2) the presentation leans toward showing how far AI capabilities scale, with as many real artifacts and decision screenshots as possible. ChatGPT opened interview round 1 (hours per day for both of us, presentation length, Part 2 interests A–I).
- **19:12:** waiting for answers to interview round 1. No project direction or role split chosen yet.

## 2026-12-11 (Part 2 chosen: virtual power plants + financial fragility)

- **Interview done** in ChatGPT (chat "Research Pivot Plan", 4 rounds). Decisions: humans verify and judge while AI does the mechanical work; one flagship plus smaller demos; Stata dropped (independent R and Python versions instead); free vs premium AI comparison optional; presentation slot is 5–10 min.
- **Options scored by ChatGPT** (its judgments, not measurements): A energy storage 4.63, C financial tail risk 4.50, B causal-inference lab 4.38, D LLMs predicting behavior 4.00.
- **Jhon chose A**, reshaped as virtual power plants (household solar + batteries) with a Taleb-style stress-testing layer. Design summary: `project/PART2_DESIGN.md`. Ian still has to review the energy assumptions; no data downloaded and no model run yet.
- **19:48–19:52:** full chat, ChatGPT's 35-row process log and 17 decision screenshots saved locally (private: they contain personal details). Report (`report/`) and `report/process_log.csv` updated with the decisions, verification architecture, plan and roles.
- **Next:** master project brief for Claude Code and a separate technical assignment for Ian.
