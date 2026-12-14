# Beyond Refusal: AI, human capital, and the economics of research production

ECON 630-02 (LLM Foundations and Economic Applications) final project by Jhon Castro and Ian Dougherty. **Presentation: Tue Dec 15, 2026, 7–9 PM.**

**The project in one page:** [the story](https://flushroyale.github.io/compsci-refusal-study/story/) ([`story/`](story/index.html)) (our talk: open it with `?present`, then ↓ / ↑ move one section at a time) · **Start here:** https://flushroyale.github.io/compsci-refusal-study/ · paper: [`final-paper/`](final-paper/index.html) · process report: [`report/`](report/index.html) · slide deck: [`deck/`](deck/index.html)

**Question:** how does AI change the cost of producing reliable economic research, and what human capital is still needed? The documented process (times, tries, AI mistakes caught, decisions) is part of the evidence.

- **Part 1 (Dec 1–5, short):** regular vs abliterated Qwen3.5-9B. The design is in [`project/DESIGN.md`](project/DESIGN.md) and the rules in [`project/RULES.md`](project/RULES.md). Only a pilot was run.
- **The pivot (Dec 11):** we changed direction in one evening, and that speed is evidence too ([`report/`](report/index.html), "The pivot as evidence").
- **Part 2 (main):** virtual power plants. Does grouping household solar and batteries create value, and does it hold up when prices spike? San Francisco (CAISO) is the main market and NYC (NYISO) the comparison. Real 2026 day-ahead prices; demand and solar are simulated.

## Status (final, Mon Dec 14, 2026)

- Spec frozen at v1.0.1 ([`vpp/SPEC.md`](vpp/SPEC.md)). Two models built separately from it: R (Jhon, [`vpp/R/`](vpp/R/)) and Python (Ian, [`vpp/python/`](vpp/python/)).
- Both read the same simulated households ([`vpp/data/synthetic/py-profiles-1/`](vpp/data/synthetic/py-profiles-1/)) and the same real prices.
- **Result (the R vs Python test T7 passed on Dec 14: 110/110 total costs agree; `vpp/VALIDATION.md` §3).** Value per household per year of joining a VPP:

  | Export credit a household gets on its own | San Francisco | New York |
  |---|---:|---:|
  | none (α = 0) | $125 | $306 |
  | half the wholesale price (α = 0.5) | $81 | $200 |
  | the full wholesale price (α = 1) | $0 | $0 |

  R and Python give these numbers independently. In our model the value comes from market access, not from coordinating the batteries. Holding a larger battery reserve (40% vs 20%) raises average cost and barely helps on the worst day.
- **Who gets the value (Program A):** with a $500 upfront payment, the home gets 40% of ten-year value in SF and 16% in NYC; the aggregator keeps the rest and carries the price risk. Computed by Ian in Python (`vpp/python/program_a.py`), checked against an independent R-side computation (`vpp/analysis/program_a/`, 144/144 rows). Program B (pay only in grid emergencies) is next work.
- **How we present:** from the story page (decision D29): open `story/?present`, then ↓ / ↑ move one section at a time. The deck is the archive.
- **Caveat:** these are wholesale values, not household bills. In California, homes are already paid for exports through net billing, usually above the wholesale price (Ian fact-checked this against the CPUC avoided-cost documentation). New York is a price comparison only: its 10 kW-per-device rule would keep our 5 kW batteries out even when pooled. Ian's design for modeling that is [`vpp/PROPOSAL_v1.1.md`](vpp/PROPOSAL_v1.1.md), kept as next work.
- Validation: [`vpp/VALIDATION.md`](vpp/VALIDATION.md). Decisions: [`report/index.html`](report/index.html) (D1–D28). Step log: [`report/process_log.csv`](report/process_log.csv).

## Reproduce

```sh
# R (conda env vpp-r: R 4.4, highs, Matrix, jsonlite, digest, testthat)
cd vpp/R && Rscript -e 'testthat::test_dir("tests/testthat")'
Rscript vpp/R/run.R --month all --profiles py-profiles-1 --alpha 0      # from the repo root; also 0.5 and 1
Rscript vpp/R/run-risk.R sf 2026-04 /abs/out/dir py-profiles-1          # reserve stress test

# Python (scipy with HiGHS, pandas, pytest)
cd vpp/python && python3 -m pytest -q
python3 run.py --market SF --months 2026-04 2026-06 2026-07 2026-08 2026-10
python3 t7_compare.py --py-stamp <stamp> --r-root ../results/R --pair <py> <r>   # T7
```

## Where things are

| Path | What |
|---|---|
| `vpp/SPEC.md` | the model specification and its change log |
| `vpp/R/`, `vpp/python/` | the two independent implementations |
| `vpp/data/` | raw and clean prices, shared simulated households |
| `vpp/results/R/`, `vpp/results/python/` | run outputs (each folder: summary, value, dispatch, tests, run.json) |
| `vpp/VALIDATION.md`, `vpp/SOURCES_CHECK.md` | tests and sources |
| `report/` | living process report, process log, decision records |
| `deck/` | the original slide deck, now the archive and offline backup (decision D29: we present from `story/`) |
| `story/` | the project as one scroll page (charts read `story/data.js`, built from the results by `story/build_data.py` and `story/make_datajs.py`; `story/check_story.py` checks every number) |
| `final-paper/` | the written paper (numbers from `final-paper/numbers.py`) |
| `project/PARALLEL_BUILDS.md` | rules for AI agents and parallel builds |
| `pivot/` | Ian's page: the pivot and his part |
| Part 1 files | `plan.md`, `setup.md`, `observations.csv`, `experiment/`, `paper/`, `share/` |
