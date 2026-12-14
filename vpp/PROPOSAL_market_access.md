# Proposal: how much value does market access create, under two kinds of VPP program?

**From Ian, Dec 14, 2026. Discussed with Jhon on Dec 14: decisions below. Program A agreed; Program B after the talk.** `SPEC.md` v1.0.1 stays in force, and nothing here changes the Tuesday talk unless we both agree. This proposal reuses parts of `PROPOSAL_v1.1.md` (the ELRP A.4 program terms, the CAISO event calendar and the $500 sign-up source) and reorganizes them around one question.

## The idea in one paragraph

The v1.0.1 runs ask whether a VPP creates value, and they split the answer in two.
- **Coordination:** dispatching the batteries together.
- **Market access:** being paid prices a single household cannot reach.

On the Python results so far, coordination on its own creates nothing and all the value is market access (details and caveats below). The next question is therefore **how much value market access creates, and how it reaches the household.**

Real VPPs pass it on in two main ways (California Energy Initiative overview; Sunrun and PG&E terms in `SOURCES_CHECK.md`):

| Program | How the household is paid | Example | Who pays |
|---|---|---|---|
| **A** | An **upfront incentive** for joining. The aggregator then earns from dispatching the batteries | $500 | the aggregator |
| **B** | **Per kWh delivered during grid emergencies** | $2/kWh | a utility program |

We model both on the same households and prices, and compare how much value each creates and who keeps it.

## What the existing work shows (and its limits)

| Finding (Python, SPEC v1.0.1, real 2026 prices, 5 months) | Value per household-year at β = 0 |
|---|---|
| Coordination value (S3 − S4n at the same export price) | **$0** in every market-month and α |
| Total VPP value at α = 0: households alone are paid nothing for exports (S3 − S4) | SF **$125**, NYC **$306** (mean of 5 months, annualized) |
| Total VPP value at α = 0.5 | SF $81, NYC $200 |
| Total VPP value at α = 1: households alone already get the wholesale price | $0 |

Caveats to keep with this finding:
- **Python only.** The numbers are not yet confirmed by T7 against R.
- **The $0 coordination result holds at λ = 0, with no peak or demand charge.** With a group peak charge (λ > 0) or a feeder limit, coordination could create value. The claim is "coordination does not create value **in our energy-only setting**", not in general.
- **Synthetic profiles.** Demand and solar are generated; only prices are real. Annual figures are scaled up from 5 months.

## The question, stated precisely

1. **Size.** How much value does market access create per household per year, in each program?
2. **Split.** How is that value divided between household and aggregator, and what does each program design imply for the split?
3. **Program B dispatch.** Does the emergency program change what the batteries do, or does it pay for discharge that would have happened anyway?
   - Under net billing a household already discharges on summer evenings, when the export credit reaches $1.19/kWh.
   - "Paid for what would have happened anyway" is value transferred, not value created.

## Program A: upfront incentive

| Term | Model value | Basis |
|---|---|---|
| Upfront payment U | $500 base; sensitivity range to find break-even | Sunrun / Ava *Resilient Home*: $500 Visa card upfront, 10-year program |
| What the aggregator gets | the right to dispatch the batteries and sell the fleet's energy at wholesale p (S4) | v1.0.1 S4. In the real program, dispatch is on weekdays, up to 4 h between 5 and 9 PM |
| Program length | 10 years, no discounting in the base case | Resilient Home terms. A discount rate as a sensitivity |
| Recurring payment | none in the base case | Resilient Home pays none. SMUD-type programs (up to $5,400 upfront + ~$440/yr) are a reference point only |
| Household keeps | its own export credit on energy it exports itself (α·p in v1.0.1) | v1.0.1 S3 |

**Value created by market access** = M = cost(S3) − cost(S4), per household-year. This is the v1.0.1 market access value, already computed.

**Outputs:**
- **Break-even upfront payment:** U\* = 10 × M, or the discounted sum. Already known in part: $500 is 40% of the SF ten-year value at α = 0, which implies U\* ≈ $1,250 in SF and ≈ $3,060 in NYC.
- **Household share** U / (10·M), and **aggregator margin** 10·M − U.
- **Payback** U / M, in years.
- How U\* moves with α: at α = 1 it is zero.

**What is new compared with v1.0.1:** almost nothing in the LP. It is a reframing of `value.csv` (upfront vs the β share) plus a break-even and discount-rate sensitivity. It can be built from existing results.

## Program B: per kWh during grid emergencies

| Term | Model value | Basis |
|---|---|---|
| Program | Based on PG&E ELRP sub-group A.4 (VPP aggregators), terms of Feb 15, 2026 | `SOURCES_CHECK.md` Dec 12 section |
| Payment π | $2.00 per kWh of incremental load reduction, exports included, netted over each event | ELRP terms §3.1–3.2 |
| Events | 3-h blocks, 18:00–20:59, May–Oct | A.4 maximum 3 h; 5 of 7 events in 2024 were 6–9 PM or 5–8 PM |
| Event days | From CAISO's Grid Emergencies History Report. Base: Oct 5–8, 2026 (12 h). Strict EEA only: 0 h. Cap: 39 h | `PROPOSAL_v1.1.md`, event calendar |
| Minimum size | 500 kW of storage per VPP. Our fleet is 100 × 5 kW = 500 kW | ELRP A.4 terms §1.1.4 |
| Penalty | none | ELRP terms §3 |
| Household's share | β of π (to decide; Tesla passes all of it through) | v1.1 discussion item 5 |
| Wholesale sales in the same hours | not allowed, no double pay | CAISO tariff §4.17.3(g) |

**Why this is also market access:** a single household cannot enroll in A.4 because of the 500 kW minimum, just as it cannot bid in the wholesale market (100 kW minimum). In both programs, aggregation is what opens the door.

**Value created** = π · Σ y − bill change, where y is the event reduction against the household's own plan without the program, netted per event. Also reported: the share of event discharge that would have happened anyway.

**What is new:** this is S5 from `PROPOSAL_v1.1.md`, including its tests T14–T16. It needs a choice of baseline tariff (see open question 1).

## How the two programs are compared

| Output | Program A (upfront) | Program B (emergency) |
|---|---|---|
| Value created by market access, $/household-year | M = S3 − S4 | π·Σy − bill change |
| Household gets | U / 10 per year | β·π·Σy |
| Aggregator keeps | M − U/10 | (1 − β)·π·Σy |
| Paid by | wholesale buyers, through the aggregator | utility ratepayers, through the program |
| Changes dispatch? | yes (S4 vs S3) | only in event hours, if at all (measured) |
| Sensitivities | U, discount rate, α, battery size | event hours (0 / 12 / 39), π, β, battery size |

Both are reported for SF. NYC has Program A only, because the event program is PG&E-specific. A NYC event program (NYISO, Con Edison) would need its own source check.

## Open questions (for Jhon)

1. **Baseline for the household alone.**
   - The v1.0.1 baseline (export paid α·p) makes Program A comparable with existing results.
   - Program B is a California program and stacks on the net billing credit; that baseline is the v1.1 `nbt` mode.
   - Option (a): both programs on the v1.0.1 baseline, simpler, but Program B is then less realistic.
   - Option (b): both on net billing for SF, more realistic, but a bigger build.
2. **Can the two programs be combined?** One aggregator could pay upfront and also enroll in ELRP. CAISO §4.17.3(g) only bars double pay for the same service in the same hours. Is a combined case in scope?
3. **Timing.** This is a new research question the day before the talk.
   - Program A can be computed from existing results tonight: break-even and split. It could be a slide 10 / backup slide.
   - Program B needs S5 built and validated on both sides, which realistically comes after Tuesday.
4. **Wording of the headline.** "Coordination alone creates no value; market access does" holds only at λ = 0, in an energy-only setting, and is Python-only until T7. Agree the exact sentence before it goes on a slide.
5. **Discounting.** Is a 10-year sum with no discount rate acceptable for the break-even, or should we use a household discount rate and give a source?

## Next steps (proposed)

1. Agree the question and open questions 1–5 with Jhon (agenda items 4 and 8).
2. If agreed, Ian computes the Program A outputs from the existing Python runs: break-even U\*, split and payback by market, month and α. After T7, the same comes from R.
3. Program B: build S5 per `PROPOSAL_v1.1.md` with the agreed baseline, then validate on both sides (T14–T16, T7). After the talk unless time allows.
4. Record the decision in the SPEC change log.

## Decisions (Dec 14, Jhon's reply)

| # | Question | Decision |
|---|---|---|
| 1 | Baseline | v1.0.1 (α × wholesale) for Program A. Net billing waits for Program B after the talk |
| 2 | Combined A + B | Next work, not before Tuesday |
| 3 | Timing | A tonight, B after the talk. Main talk stays on v1.0.1; A is a backup slide and a story-page section |
| 4 | Headline | "In our energy-only setting, coordinating batteries creates no value on its own; access to markets a single household cannot reach creates all of it." Jhon reports R matches Python to the dollar; the formal T7 is pending |
| 5 | Discounting | Plain 10-year sum as the base case; 3% and 7% as a sensitivity, labelled as our assumptions |

Both sides compute Program A independently (Jhon from R, Ian from Python) as a second cross-check.

## Program A results (Python, base battery 10 kWh / 5 kW, U = $500, 10 years)

`vpp/python/program_a.py` → `vpp/results/python/20261214T230158Z_program_A/` (same numbers as the first run, `20261214T224736Z_program_A`, plus the R-side measures). M = mean of the five annualized months. Payment at the start, M at the end of each year. Payback here is discounted and fractional. Checked against the R-side analysis on R's definitions: all 144 grid rows and 48 risk values match (`vpp/VALIDATION.md` §3).

| Market | α | M, $/hh-yr (month range) | Break-even U\*: plain / 3% / 7% | Household share of U\* at $500 (plain) | Payback, years (plain / 7%) | Aggregator PV margin if every year were the worst month (plain / 7%) |
|---|---|---|---|---|---|---|
| SF | 0 | 125 (79–202) | 1,254 / 1,070 / 881 | 40% | 4.0 / 4.8 | +287 / +53 |
| SF | 0.5 | 81 (57–128) | 810 / 691 / 569 | 62% | 6.2 / 8.4 | +67 / −102 |
| NYC | 0 | 306 (113–613) | 3,064 / 2,613 / 2,152 | 16% | 1.6 / 1.8 | +626 / +291 |
| NYC | 0.5 | 200 (99–375) | 2,000 / 1,706 / 1,405 | 25% | 2.5 / 2.8 | +495 / +199 |
| both | 1 | 0 | 0 | – | never | −500 |

With the Powerwall 3 (13.5 kWh / 11.5 kW), break-even at α = 0 (plain) rises to $1,531 in SF and $3,612 in NYC.

**Reading.**
- $500 is below break-even in every case except α = 1.
- At α = 0 the aggregator still covers $500 even if every year looked like the worst month in our sample (SF +$53 at 7%).
- At α = 0.5 in SF, a $500 payment loses money under that worst case once discounted.
- At α = 1 the households alone already get the wholesale price, access adds nothing, and any upfront payment is a loss.
- The month swing overstates year-to-year risk: seasons are predictable, and our sample is one year.
