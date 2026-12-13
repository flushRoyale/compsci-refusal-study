# Jhon’s speaking segment

**About 75–90 seconds.** Use with the [two results slides](results_slides_draft.html). The figures come from the R rehearsal runs. The independent Python comparison and the one-mode battery sensitivity are pending.

## Slide 1. What creates the value? (about 35 seconds)

> We held battery and solar capacity fixed. Pooling helped because the VPP received a better export price. Take San Francisco in April. For the 100-household fleet, the modeled gain is about $785 when households receive no export credit. It falls to $542 when they get half the wholesale price. When they get the same export price as the VPP, the advantage disappears. These are monthly wholesale values for simulated households.

[Export-credit sensitivity and run IDs](export_credit_sensitivity.csv)

## Slide 2. Does holding more in reserve help? (about 30 seconds)

> We scheduled the batteries using prices from one week earlier, then settled that schedule at the prices that actually occurred. Raising the reserve from 20 to 40 percent increased average daily cost in both months. It did help on the worst day in San Francisco, where cost went from about $46 to $43. In New York, even the worst day's net revenue fell. The reserve trade-off differed by market.

[San Francisco run](../../vpp/results/R/risk_sf_2026-04/summary.csv) · [New York run](../../vpp/results/R/risk_nyc_2026-07/summary.csv)

## Close. Where did human judgment matter? (about 15 seconds)

> A check exposed a flaw in our benchmark. At negative prices, the model can earn money by curtailing solar and importing more electricity. We corrected the benchmark and kept that assumption visible. The tools helped us run and check the model. We still had to decide what the model represented and what the results could support.

[Frozen spec change log](../../vpp/SPEC.md#change-log)

## If asked

- **Why does the advantage disappear?** With a zero peak charge, no shared feeder constraint, and the same export prices, the fleet objective separates into the same household problems. S4n checks the separability when export prices match S3.
- **Can the fleet earn the estimate under actual market rules?** The model checks fleet capacity and credits exports below its modeled 100 kW threshold. It also allows simultaneous charging and discharging, which can earn modeled import revenue during negative-price hours. Both assumptions matter for interpreting the dollar figures.
- **Does the spike chart show fragility?** The schedule and the set of stressed hours stay fixed, so settlement changes linearly with the multiplier. The chart measures which schedule is more exposed to the selected hours.
- **Are these household bill savings?** We score flows at wholesale prices with synthetic demand and solar. Household compensation and actual retail tariffs require separate accounting.
- **What has been independently validated?** Keep the two R price-loader builds separate from the planned R-versus-Python model check. The rehearsal results come from the R model.
