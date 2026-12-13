# R1 and R2 stress-test decisions

December 12, 2026. Jhon approved this first fixed-schedule comparison on December 12. This is a sensitivity protocol alongside the frozen specification. The frozen specification sets the prior-week price forecast, the common evaluation window, and reserves of 20% and 40%. The choices below determine how the two strategies are compared.

## 1. Day-ahead planning and battery state

Optimize one local operating day at a time with forecasts from the same local hours seven days earlier. Begin the first scored day at 50% state of charge and carry each battery's end-of-day state forward. Keep the specification's end-of-horizon constraint within each daily solve. Omit the first seven days of each market-month. Retain UTC timestamps for audit and flag any exceptional local-hour mapping before scoring. Run SF April and NYC July first.

## 2. Settlement and shocks

For the first comparison, freeze each forecast-based schedule and price its planned imports and exports at the realized wholesale price. A scheduled export can settle at a negative price if the forecast missed the sign. Label this as a fixed-schedule settlement experiment. The rule against unpaid exports applies when constructing the schedule using the forecast. A controller that curtails after seeing realized prices would be a separate experiment with an explicit balancing rule.

For the spike stress, select the five highest positive realized-price hours in each scored market-month, using UTC order for ties. Keep those same hours and schedules at multipliers 1, 2, 5, and 10. Calculate daily fleet cost, mean daily cost, and worst day for both strategies. With fixed dispatch and a fixed set of stressed hours, the cost is affine in the multiplier, so the experiment measures exposure and cannot demonstrate curvature. Hold demand and solar shocks until Jhon and Ian agree on how the system balances unexpected changes.

## 3. Checks and outputs

- Derive a short hand-worked forecast and settlement example before implementation. Check the lag, carried state, same scored hours, and a forecast sign error that leads to an export settling at a negative price.
- Verify every schedule's battery limits and planned energy balance. Confirm the spike cost change equals the multiplier increment times the signed exposure at the selected hours.
- Save a daily results CSV, run settings and input hashes, and a chart comparing the 20% and 40% strategies. Label the results as modeled wholesale costs with synthetic demand and solar.
- Leave R3 and CVaR for the later specification update and tail-calculation validation.

### Hand-check fixture

Use a two-hour test with no household demand or solar, a lossless 1 kWh battery, a 1 kW power limit, and initial and terminal state of charge of 0.5 kWh. A prior-week forecast of $0.01 and $0.10 per kWh leads to importing 0.5 kWh in hour 1 and exporting 0.5 kWh in hour 2. Both reserve levels permit this schedule. Forecast cost is −$0.045. If the realized prices are $0.04 and −$0.03, fixed-schedule settlement costs $0.035. An unchanged schedule scored at the forecast instead of the realized prices would fail this check.

## Replication prompt

> Independently reproduce the R1 and R2 fixed-schedule stress test in this document from frozen SPEC v1.0.1 and the cleaned hourly price inputs. Use the specified planning and settlement rules. Build and pass the hand checks first. Use common synthetic demand and solar input fixtures prepared for both implementations, with seed 42 and recorded input hashes. For a same-language reproduction, the existing generator creates these inputs from the cleaned local calendar. Produce hourly schedules, daily realized costs at the four spike multipliers, and mean and worst daily fleet costs. Record assumptions and failures. For an independent Python replication, follow BRIEF §4 and preserve independence until T7.

From the repository root, the R entry point takes the market, local month, and a new absolute output directory.

```sh
/opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla vpp/R/run-risk.R sf 2026-04 /tmp/vpp-risk-sf-april
/opt/anaconda3/envs/vpp-r/bin/Rscript --vanilla vpp/R/run-risk.R nyc 2026-07 /tmp/vpp-risk-nyc-july
```

The baseline run outputs and the comparison chart are under `vpp/results/R/`. Independent Python replication should follow BRIEF §4 and first agree on the shared demand and solar fixtures with Jhon.
