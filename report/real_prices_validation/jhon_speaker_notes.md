# Jhon’s speaking segment

**About 90 seconds.** Updated Dec 14 after the decisions in process log L95. Slide 8 now uses the shared households (`py-profiles-1`) that both the R and the Python model read, so the numbers below are the ones T7 checks. The unit is now **dollars per household per year** (mean of the five 2026 months, scaled to a year), not dollars per month for the whole fleet. The line marked [after T7] is said only if T7 passes.

## Slide 8. What creates the value? (about 35 seconds)

> We kept the batteries and the solar the same, and changed only one thing: who sells the exports. Pooled together, a hundred homes can sell into the wholesale market. On its own, a home can't. If a home gets nothing for its exports on its own, the VPP is worth about $125 a year per home in San Francisco and about $306 in New York. If it gets half the wholesale price, that drops to $81 and $200. If it gets the full price, the value is zero. So in our model the value comes from market access, not from coordinating the batteries.
>
> Two models, one in R and one in Python, built separately from the same spec, give the same numbers. (T7 passed Dec 14: 110 of 110.)

Backup numbers if asked: a $500 sign-up bonus pays back in about 4 years in San Francisco and about 1.6 years in New York (no export credit for the home on its own). July is the best month in New York ($613 a year); August is the best in San Francisco ($202).

Evidence: `vpp/results/R/*_py-profiles-1_a*` (30 runs, process log L96); `vpp/results/python/20261213T090325Z_*`; `vpp/VALIDATION.md` (T7).

## Slide 8, one more sentence: the California caveat (about 10 seconds)

> One honest caveat. This is a home that can only sell at wholesale. In California, a home with solar already gets paid for its exports through net billing, often more than the wholesale price. There, a VPP has to earn on top of that, through program payments. That is our next step.

Evidence: `vpp/PROPOSAL_v1.1.md` (Ian); CAISO tariff §4.17.3(g) (no double payment); backup slide.

## Slide 9. Does holding more in reserve help? (about 30 seconds)

> We scheduled the batteries using prices from one week earlier, then settled that schedule at the prices that actually occurred. Raising the reserve from 20 to 40 percent increased average daily cost in both months. On the worst day in San Francisco it barely helped: cost went from about $47 to $46. In New York, even the worst day's net revenue fell, from about $31 to $27. Extra reserve costs money on average and buys very little protection.

Same shared households as slide 8 (rerun Dec 14, process log L98). Only R has the risk layer, so this test is not part of the R vs Python check. If asked: "That test is R only."

Numbers at multiplier 1 (no extra spike): SF April mean daily cost $9.49 (20%) vs $13.17 (40%), worst day $47.33 vs $46.25. NYC July mean daily net revenue $93.86 vs $80.89, worst day $30.88 vs $26.80.

[San Francisco run](../../vpp/results/R/risk_py-profiles-1_sf_2026-04/summary.csv) · [New York run](../../vpp/results/R/risk_py-profiles-1_nyc_2026-07/summary.csv) · earlier runs on R's own households: `vpp/results/R/risk_sf_2026-04/`, `risk_nyc_2026-07/` (kept as evidence)

## Slide 11. Where human judgment mattered: add one line (about 10 seconds)

> The biggest catch came from domain knowledge. Our AI-drafted design assumed a home earns nothing for its exports on its own. Ian knew that California already pays for exports through net billing, and the tariff documents confirmed it. That changed how we state our headline.

Evidence: process log L83–L88 (Ian); `vpp/PROPOSAL_v1.1.md`.

## Close. Where did human judgment matter? (about 15 seconds)

> A check exposed a flaw in our benchmark. At negative prices, the model can earn money by curtailing solar and importing more electricity. We corrected the benchmark and kept that assumption visible. The tools helped us build and check the model. We still had to decide what the model represented and what the results could support.

[Frozen spec change log](../../vpp/SPEC.md#change-log)

## If asked

- **Why does the advantage disappear at the full price?** With no peak charge, no shared feeder limit and the same export price, the fleet's problem splits into the same problems each household solves alone. S4n checks that split.
- **Why not model net billing?** We wrote the design for it (Ian's v1.1: PG&E retail rates, the hourly net billing credit, and a program like PG&E's ELRP at $2/kWh during grid events). It would roughly double both builds, so it is the next step, not part of today's result.
- **Can the fleet earn this under real market rules?** CAISO needs at least 100 kW, which 100 homes × 5 kW meets. NYISO also needs at least 10 kW per device, so our 5 kW batteries couldn't join there; an 11.5 kW Powerwall 3 could. The model still credits exports in hours below the 100 kW bid and counts those hours separately.
- **Negative prices?** In those hours the model can charge and discharge at the same time. Ian measured it: about 3% of the VPP value at most (3.04% in the worst month), and those hours add nothing to the value gap.
- **Are these household bill savings?** No. They are wholesale values with simulated demand and solar. Bills and payments to households need separate accounting.
- **What did the model leave out?** Capacity (resource adequacy) payments, September and the winter months, and the Powerwall's lower charging limit.
- **Isn't part of this a transfer?** Yes. Export credits and program payments are paid by other ratepayers, so part of what a home gains is a transfer, not new value.
