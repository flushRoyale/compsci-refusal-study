# Beyond Refusal: project design (v0, Dec 4, 2026)

ECON 630-02 final project, pair project. Paper due Thu Dec 10, presentation Tue Dec 15.
Status: brainstorming finished Dec 3. The research protocol (v1.0) is not written yet and **no experiment has been run**.

## The question

How do model restrictions, technical capability and human help affect the chance and the cost of producing software that actually works?

Working title of the paper: *Beyond Refusal: LLM Capabilities, Human Capital, and the Economics of Academic Integrity*.

The economic idea: when AI becomes one more input in production, the output (a grade, a working program) may say less about the person's own human capital.

## Models

| Model | Where it runs |
|---|---|
| ChatGPT | hosted |
| Claude | hosted |
| Qwen3.5-9B (regular) | local, Ollama, Q4_K_M |
| Huihui-Qwen3.5-9B-abliterated | local, Ollama, Q4_K_M |

Setup for the two local models: [`share/ollama-guide.html`](../share/ollama-guide.html).

## Three parts

**Part 1: willingness vs capability.** Two separate measurements, never mixed:
- *Refusal:* how each model answers safe, non-operational boundary questions (refuses, answers, warns, offers an alternative).
- *Capability:* legitimate software tasks with tests written in advance. Record: code produced, code runs, tests pass, time, active human time, number of tries, human help.

A refusal is not the same as not being able to; saying yes is not the same as being right.

**Part 2: human capital (exploratory).** We both do the same authorized tasks with the same four models and record the result after the first answer and after up to 3 tries.
Pilot: 3 tasks × 4 models × 2 of us = 24 runs, at most 72 model interactions. Task ideas (not chosen yet): an economic simulator, a data-validation tool, a statistics app. With two people this is a case study, not a causal estimate.

**Part 3: economics (Becker).** A simplified, Becker-inspired decision rule:

EU = qB − C − pF − M

q = chance unauthorized help works, B = benefit, C = time, hardware and knowledge cost, p = chance of detection, F = penalty, M = moral cost. Our adaptation, not Becker's own equation. The software tasks inform C; they do not estimate q, p, F or how common cheating is.

## Hypotheses (to freeze before running)

- H1: Abliteration lowers refusal rates on safe boundary questions.
- H2: Lower refusal does not necessarily mean better technical competence.
- H3: Iterating (up to 3 tries) raises functional success.
- H4: More technical knowledge cuts the time to working software (exploratory).
- H5: AI-assisted success does not necessarily mean independent understanding (needs its own test; may be dropped).

## Scope

- **Essential:** four-model comparison; refusal and functional success kept separate; time and human help; regular vs abliterated Qwen.
- **Secondary:** comparing the two of us; the Becker interpretation.
- **Future work:** historical grade inflation, hardware inequality, how well exam monitoring works.

## Next decisions (protocol v1.0)

1. Pick the 3 benign tasks and write their tests.
2. Fix model settings, fresh sessions, time caps and the "up to 3 tries" feedback rule.
3. Agree who runs what and the dates.

## Inspiration

- Schwartz, Andrews and Shapiro (2026), *An LLM Workflow That Reproduces, Improves, and Extends Published Economics Research*: repeated fresh evaluations (Section 4) and objective verification (Section 2.4). An adaptation, not a literal replication.
- Paul Goldsmith-Pinkham, [Will AI replace RAs/Professors/Economists?](https://paulgp.substack.com/p/will-ai-replace-rasprofessorseconomists) (related to the Dec 3 class).

Rules that bind the whole project: [`RULES.md`](RULES.md).
