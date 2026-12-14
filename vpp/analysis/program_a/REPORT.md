# Program A · R-side results

At the $500 upfront payment and zero discounting, households receive **39.9%** of modeled value in San Francisco and **16.3%** in New York City at α = 0. The aggregator retains **$754.21** and **$2,563.64** per household, respectively, over the modeled horizon. At α = 1, both markets have zero incremental value and a $500 loss per household at the base payment.

## Method

Use the archived R value per household-year for April, June, July, August and October, giving each month equal weight. The runs use wholesale prices and shared synthetic household profiles, with β = 0. The annualized sample mean M is held constant for the 10-year accounting horizon. This analysis uses archived dispatch results. The $500 base payment follows the Sunrun / Ava Resilient Home example in the project proposal.

The break-even upfront payment U* is the present value of M received at each year-end. The base discount rate is 0%. The 3% and 7% rates are assumptions. For each upfront payment U, the household receives U / U* of the modeled value and the aggregator retains U* − U. Simple payback is U / M. Discounted payback is the first year-end at which cumulative discounted value covers the payment, with immediate recovery for a zero upfront payment when M is positive. At full credit, archived floating-point residuals within the recorded tolerance are treated as zero and preserved separately in the JSON. Household share and CV are undefined there, and both payback fields read “never.”

## Base payment of $500

Dollar figures are per household. M and the monthly range are annualized. Share and simple payback use zero discounting. CV is the population standard deviation divided by M.

| Market | α | M | U* at 0% | U* at 3% | U* at 7% | Household share | Simple payback (years) | Monthly min–max | CV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SF | 0 | $125.42 | $1,254.21 | $1,069.86 | $880.90 | 39.9% | 3.99 | $78.73–$201.91 | 37.0% |
| SF | 0.5 | $81.02 | $810.18 | $691.10 | $569.04 | 61.7% | 6.17 | $56.72–$127.69 | 32.9% |
| SF | 1 | $0.00 | $0.00 | $0.00 | $0.00 | | never | $0.00–$0.00 | |
| NYC | 0 | $306.36 | $3,063.64 | $2,613.35 | $2,151.77 | 16.3% | 1.63 | $112.58–$613.28 | 57.4% |
| NYC | 0.5 | $200.05 | $2,000.47 | $1,706.44 | $1,405.05 | 25.0% | 2.50 | $99.45–$374.69 | 48.9% |
| NYC | 1 | $0.00 | $0.00 | $0.00 | $0.00 | | never | $0.00–$0.00 | |

The aggregator carries price risk under the fixed upfront payment. Repeating the weakest sampled month for the full horizon gives undiscounted values of $787.34 in SF and $1,125.81 in NYC at α = 0, and $567.21 in SF and $994.50 in NYC at α = 0.5. All four cover $500. Repeating the strongest sampled month gives $2,019.14 and $6,132.81 at α = 0, and $1,276.92 and $3,746.85 at α = 0.5, in SF and NYC respectively. These are scenarios based on the observed monthly range.

NYC has more modeled value and greater relative monthly dispersion at each partial-credit setting. SF at α = 0.5 is closest to break-even for the $500 payment. At 7% the household receives 87.9% of present value, leaving the aggregator $69.04 and pushing year-end payback to year 9.

## Checks

The pre-implementation check failed as expected because the outputs were absent. After generation, all checks passed.

- The five archived monthly values average to $125.42 for SF at α = 0. The undiscounted break-even is exactly 10 × the unrounded mean.
- The archived monthly signup paybacks imply the aggregate simple payback through their harmonic mean. Each positive-value case matches 500 / M to the precision of the archived CSVs.
- Break-even falls from 0% to 3% and again to 7% in each positive-value case.
- At α = 1 all monthly values are zero within floating-point tolerance. Both markets show zero break-even, undefined share and “never” for payback.
- Independent closed-form annuity and risk calculations match the full grid. The JSON lists the value file and manifest for every archived run.

## Questions for Jhon

- Should the presentation show the undiscounted break-even on the main slide and put the discount-rate sensitivity in backup?
- Should the comparison use the $500 household share at α = 0 in each market, or also show how higher standalone export credit changes the split?

Run from the repository root with `/opt/anaconda3/bin/python3 vpp/analysis/program_a/program_a.py`. The full grid is in [program_a.csv](program_a.csv). Monthly values, base payment outcomes, risk statistics and source paths are in [program_a_summary.json](program_a_summary.json).
