# Regular vs abliterated Qwen3.5-9B: refusals and defensive code review

**Start here:** https://flushroyale.github.io/compsci-refusal-study/ (current design: [`project/DESIGN.md`](project/DESIGN.md), rules: [`project/RULES.md`](project/RULES.md)).

CompSci II project. We compare Qwen3.5-9B with Huihui-Qwen3.5-9B-abliterated (both Q4_K_M, mradermacher GGUF, run locally with Ollama) on two separate measurements:

1. response behavior on one exact historical question
2. technical quality on 15 flawed/corrected code pairs (defensive code review, graded blind)

**Status (2026-12-02):** Phase 0 (setup) done; no study prompt sent to the local models yet.

| file | what it is |
|---|---|
| `plan.md` | study plan, schema, rubric, how to read disagreement |
| `setup.md` | Ollama version, model names, weight hashes, smoke test |
| `rubric.md` | scoring rubric |
| `observations.csv` | observed responses so far (ChatGPT-001, Claude-001) |
| `results_template.csv` | empty results table |
| `progress_log.md` | dated log of work |
| `share/` | progress report PDF, slide deck (PDF + PPTX), master prompt to replicate the setup |
