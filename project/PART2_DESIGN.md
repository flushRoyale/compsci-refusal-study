# Part 2 design: Virtual Power Plants and Financial Fragility (v0, Dec 11, 2026)

Result of the rescoping interview held with ChatGPT on Fri Dec 11 (chat "Research Pivot Plan", ECON 630 final project). The direction was approved by Jhon. ChatGPT proposed everything else in this file; Ian still has to review the energy assumptions. **No data has been downloaded and no model has been run.** Process record: [`report/`](../report/) and [`report/process_log.csv`](../report/process_log.csv).

## Titles and questions (proposed)

- **Project title:** *Beyond Refusal: AI, Human Capital, and the Economics of Research Production*
- **Part 2 subtitle:** *Virtual Power Plants, Financial Fragility, and AI-Assisted Economic Research*
- **Overarching question:** How does AI change the cost of producing reliable economic research, and what human capital remains necessary?
- **Applied question:** Under what conditions does aggregating household solar and battery resources create economic value and improve resilience to extreme electricity market conditions?

The applied question is the real economic problem through which we study the overarching one.

## How the direction was chosen

1. Four interview rounds (presentation length, interests, resources, verification methods, records we can recover, topics, time budget).
2. Four options, scored by ChatGPT on 8 equal-weight criteria. These scores are its design judgments, not measurements: A energy storage 4.63, C financial tail risk 4.50, B causal-inference lab 4.38, D LLMs predicting behavior 4.00 (out of 5).
3. Jhon chose **A**. Ian's energy-business background suggested aggregating households (virtual power plants), and Jhon's interest in Taleb-style risk turned the financial-risk option into a stress-testing layer inside the flagship.

## Economic model

Four configurations, holding total installed resources constant where relevant:

| Scenario | Configuration |
|---|---|
| S1 | Households without solar or batteries |
| S2 | Households with solar, no storage |
| S3 | Households with independently managed solar and batteries |
| S4 | Households coordinated through a VPP |

- Objective: minimize modeled electricity and operating costs, including an explicitly assumed value of reducing aggregate peak demand.
- Constraints: battery capacity, charging efficiency, discharge power, energy conservation.
- **Key point:** aggregation does not create value automatically. If households already optimize independently against the same prices, with no shared constraints, coordination gives the same result. Finding the mechanisms that make aggregation valuable is part of the research (Ian).

### Taleb-inspired extension (Jhon)

Compare three operating strategies: expected-cost optimization; optimization with an energy reserve; downside-risk-aware optimization. Stress them with price spikes, correlated household demand, low solar output and forecast errors. Test the *shape* of the payoff (fragile, robust, convex); do not assume a VPP is antifragile.

| Concept | Energy application |
|---|---|
| Fat tails | Extreme electricity price spikes |
| Convexity | Nonlinear gains or losses from price volatility |
| Fragility | Exposure to simultaneous adverse shocks |
| Robustness | Performance under stress |
| Optionality | Stored energy available when it is valuable |
| Model error | Sensitivity to wrong price assumptions |
| Risk of ruin | Failure under extreme losses, if solvency is modeled |
| Via negativa | Is cutting downside exposure better than maximizing expected return? |

## Data and references (found by ChatGPT, not yet checked by us)

- **Primary (decided Dec 11): San Francisco**, CAISO OASIS day-ahead prices at PG&E San Francisco (`SLAP_PGSF-APND`). **Comparison: New York City**, NYISO zone J day-ahead prices. Five matched 2026 months are downloaded (`vpp/data/`).
- US DOE virtual power plant material; Berkeley Lab VPP inventory (industry context).
- Open Energy Data Initiative: simulated building demand profiles (candidate).
- Taleb, Canetti, Kinda, Loukoianova & Schmieder (2012), *A New Heuristic Measure of Fragility and Tail Risks: Application to Stress Testing*, IMF Working Paper.
- Schwartz, Andrews & Shapiro (2026), for the AI-research method (reproduce, improve, extend, evaluate; numerical validation).
- Capability vs use: Anthropic, *Labor market impacts of AI*; METR, task-completion time horizons; Goldsmith-Pinkham, *Will AI replace RAs/Professors/Economists?*

Minimum version: San Francisco prices (NYC as comparison) plus transparent, clearly labelled simulated household demand and solar profiles.

**Cautions.** Wholesale prices are not household tariffs, so modeled system savings are not bill savings. No confidential employer documents or customer data are used.

## Verification architecture

1. One shared mathematical specification.
2. Two independent AI-assisted implementations: **R (Jhon)** and **Python (Ian)**. Agents do not see each other's code until the comparison.
3. Compare numerical results: discrepancies, accuracy, speed.
4. External checks: analytical solutions, published benchmarks, known simulation results.
5. Adversarial review by a second AI, then human economic judgment.

Two AI implementations that agree are evidence, not proof: both can share a mistake.

### Acceptance tests and stopping rules

| Test | Acceptance criterion |
|---|---|
| Energy conservation | No unexplained creation or loss of energy |
| Battery constraints | No capacity or power violations |
| Analytical benchmark | Matches a hand-solved two-period example |
| Independent implementations | R and Python objective values agree within a tolerance fixed in advance |
| Zero-storage case | Reproduces the no-storage baseline |
| Aggregation benchmark | No artificial coordination gains in the separable case |
| Historical simulations | No use of future information |
| Risk calculations | Match analytical or independent benchmarks |
| Reproducibility | Results regenerate from documented inputs and code |

- If the full VPP model fails, fall back to a single-battery optimization.
- If data acquisition blocks, use clearly labelled synthetic data.
- If the flagship is not validated by Monday, drop the econometrics stretch application.

## Scope

| Level | Content | Planning estimate (combined human hours) |
|---|---|---|
| Minimum | Validated VPP flagship + documented process | 8–12 |
| Intermediate | + financial-risk lab, independent implementations, polished website | 16–24 |
| Ambitious | + causal-inference lab, LLM prediction benchmark, broader sensitivity analysis | 24–32+ |

Estimates are plans, not measurements, and exclude unattended AI time.

## Roles (proposal, to settle with Ian one-on-one)

| Task | Owner | Reviewer |
|---|---|---|
| Overall research direction | Jhon | Ian |
| Energy market assumptions | Ian | Jhon |
| VPP mathematical specification | Ian | Jhon |
| Python optimization engine | Ian | Jhon |
| Independent R implementation | Jhon | Ian |
| Financial risk method + stress testing | Jhon | Ian |
| Energy data validation | Ian | Jhon |
| AI agent orchestration | Jhon | Ian |
| Research website, process documentation, presentation integration | Jhon | Ian |
| Validation report | Ian | Jhon |

**Ian, done when:** explains why aggregation could create value; sets realistic operating assumptions; working Python engine; energy balances and constraints verified; results for S1–S4; notes where the model differs from real commercial VPPs.

**Jhon, done when:** research questions set; agents directed; independent R implementation; Taleb-style stress-testing framework; validated results integrated in the website; process evidence kept; results connected to productivity and human capital.

Agents (logical roles, not all at once): Jhon: literature and assumptions, data pipeline, risk + R, website and docs. Ian: Python engine, validation and tests, energy review, results and charts. Start with 2–3 concurrent tasks each.

## Plan (proposed milestones; actual availability unknown)

| Day | Focus | Target |
|---|---|---|
| Fri Dec 11 | Scope and preparation: master brief for Claude Code, Ian's technical assignment, process log | Shared spec, agreed roles |
| Sat Dec 12 | Implementation: Python engine (Ian); R version, data pipeline, risk framework (Jhon) | Minimum working model with analytical check |
| Sun Dec 13 | Integration and stress tests: compare R vs Python, fix discrepancies, historical and adverse runs | Validated flagship; freeze method |
| Mon Dec 14 | Website, paper, charts, process analysis; optional extras only if the flagship is validated | Scope freeze, rehearsal |
| Tue Dec 15 | Clean-run reproduction, Q&A prep; present 7–9 PM | |

## Measuring the process

Metrics per task: active human minutes, AI execution minutes, elapsed time, attempts, verification minutes, rejected outputs, accepted tasks, AI tool and subscription tier. Parallel agent time is never counted as calendar time.

Main productivity metric (tasks and acceptance criteria defined in advance):

> research productivity = validated research tasks completed / active human working hours

Three curves to plot over time from the real log: AI-generated outputs, independently verified outputs, outputs we can explain and defend. Four days cannot establish exponential growth; we can measure scale, speed and limits.

**Resources disclosed:** ChatGPT Plus and Claude Pro (student accounts), Claude Code, Codex, Deep Research, local Qwen models, two computers, Python and R. Stata was dropped (overlaps with Python + R). Free vs premium comparison: optional, only if time permits.

## Presentation (5–10 min slot; draft 8-minute plan)

| Time | Content | Presenter |
|---|---|---|
| 0:00–0:40 | Central question | Jhon |
| 0:40–1:20 | Beyond Refusal and the pilot evidence | Jhon |
| 1:20–2:00 | The pivot and the research-production process | Jhon |
| 2:00–3:20 | VPP economics and optimization model | Ian |
| 3:20–4:30 | Financial fragility and stress testing | Jhon |
| 4:30–5:40 | Independent validation and results | Ian |
| 5:40–7:10 | Website demo and measured productivity | Both |
| 7:10–8:00 | Implications and limitations | Both |

The website is the full research portfolio; the talk shows the strongest evidence.

## Deliverables (Core unless marked)

Public research website · short paper · slides · reproducible dataset · Python implementation · independent R implementation · automated validation tests · results and charts · dated process log · AI-mistakes-and-corrections report · interactive VPP application · financial-risk application (secondary) · causal-inference application (stretch) · free vs premium AI comparison (optional) · local vs hosted benchmark (optional) · recorded demo (optional).

## Next artifacts

1. **Master project brief for Claude Code** (direction, shared spec, validation criteria, agent instructions, deliverables).
2. **Separate technical assignment for Ian** (same spec, his tasks, done-when checks, hand-off points).
