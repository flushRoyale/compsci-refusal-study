# Program A from the archived Python runs

## Method

For each market and individual export credit α, I selected the β = 0 rows for April, June, July, August and October 2026. Each month's input is the archived annualized S3–S4 value in USD per household-year. The five inputs receive equal weight in M. The Python runs use observed wholesale prices and synthetic household demand and solar. Each run's market, month and battery configuration were checked against its metadata. The JSON lists both source files for every run.

The model repeats M for 10 years with receipts at year-end. Break-even U* is the present value of those receipts. The household receives U upfront, its share is U/U*, and the aggregator retains U* − U before any additional costs. The base discount rate is 0%. The 3% and 7% rates are assumptions. The base upfront payment is $500, as in the Sunrun / Ava Resilient Home example identified in the proposal.

Simple payback is U/M. Discounted payback is the first year-end with cumulative receipts at least U, so a zero upfront payment with positive receipts has zero simple payback and a first qualifying year-end of 1. At full individual export credit, archived monthly inputs are retained in the JSON and solver residuals are treated as zero in the economic calculations. Both payback fields are “never” and shares and CV are undefined in those cases.

The monthly range and population CV describe the spread of the five annualized inputs. The worst- and best-month worlds repeat the lowest and highest annualized inputs for the full horizon at the base rate.

## Base battery

| Market | α | M | U*(0%) | U*(3%) | U*(7%) | $500 share at 0% | Simple payback (years) | Monthly min–max | CV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SF | 0 | $125.42 | $1,254.21 | $1,069.86 | $880.90 | 39.9% | 3.99 | $78.73–$201.91 | 0.370 |
| SF | 0.5 | $81.02 | $810.18 | $691.10 | $569.04 | 61.7% | 6.17 | $56.72–$127.69 | 0.329 |
| SF | 1 | $0.00 | $0.00 | $0.00 | $0.00 |  | never | $0.00–$0.00 |  |
| NYC | 0 | $306.36 | $3,063.64 | $2,613.35 | $2,151.77 | 16.3% | 1.63 | $112.58–$613.28 | 0.574 |
| NYC | 0.5 | $200.05 | $2,000.47 | $1,706.44 | $1,405.05 | 25.0% | 2.50 | $99.45–$374.69 | 0.489 |
| NYC | 1 | $0.00 | $0.00 | $0.00 | $0.00 |  | never | $0.00–$0.00 |  |

| Market | α | Worst-month world | Covers $500 | Best-month world |
|---|---:|---:|:---:|---:|
| SF | 0 | $787.34 | Yes | $2,019.14 |
| SF | 0.5 | $567.21 | Yes | $1,276.92 |
| SF | 1 | $0.00 | No | $0.00 |
| NYC | 0 | $1,125.81 | Yes | $6,132.81 |
| NYC | 0.5 | $994.50 | Yes | $3,746.85 |
| NYC | 1 | $0.00 | No | $0.00 |

## Powerwall 3 sensitivity

Python only, no R counterpart. The runs use 13.5 kWh and a single 11.5 kW power limit, which overstates charging relative to the datasheet's 5 kW limit.

| Market | α | M | U*(0%) | U*(3%) | U*(7%) | $500 share at 0% | Simple payback (years) | Monthly min–max | CV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SF | 0 | $153.06 | $1,530.61 | $1,305.64 | $1,075.04 | 32.7% | 3.27 | $110.85–$230.85 | 0.290 |
| SF | 0.5 | $107.95 | $1,079.55 | $920.88 | $758.23 | 46.3% | 4.63 | $73.48–$160.59 | 0.277 |
| SF | 1 | $0.00 | $0.00 | $0.00 | $0.00 |  | never | $0.00–$0.00 |  |
| NYC | 0 | $361.18 | $3,611.84 | $3,080.97 | $2,536.80 | 13.8% | 1.38 | $169.86–$729.62 | 0.560 |
| NYC | 0.5 | $250.72 | $2,507.22 | $2,138.71 | $1,760.97 | 19.9% | 1.99 | $158.57–$459.43 | 0.445 |
| NYC | 1 | $0.00 | $0.00 | $0.00 | $0.00 |  | never | $0.00–$0.00 |  |

| Market | α | Worst-month world | Covers $500 | Best-month world |
|---|---:|---:|:---:|---:|
| SF | 0 | $1,108.45 | Yes | $2,308.53 |
| SF | 0.5 | $734.75 | Yes | $1,605.85 |
| SF | 1 | $0.00 | No | $0.00 |
| NYC | 0 | $1,698.64 | Yes | $7,296.22 |
| NYC | 0.5 | $1,585.71 | Yes | $4,594.31 |
| NYC | 1 | $0.00 | No | $0.00 |

## Findings and open questions

- The base battery's worst-month world covers the $500 payment in both markets when individual export credit is below wholesale. The narrowest cushion is in SF at α = 0.5. At the assumed 7% rate, that same case reaches discounted payback in year 9.
- NYC has higher mean value and higher relative month-to-month variation than SF at both positive-value credit levels. The larger battery raises mean value in both markets at those credit levels.
- Which individual export credit best represents the households eligible for a wholesale-access contract? How representative are the sampled months of annual receipts over the modeled horizon?

## Verification

- The independently computed mean of SF's five α = 0 source values equals the reported M. The same check passed across both batteries, markets and all credit levels, allowing only floating-point residuals at full credit.
- U*(0) equals 10 × M. The discounted values match the closed-form annuity and decrease strictly as the discount rate rises in positive-value cases.
- The $500 simple payback equals 500/M and agrees with the harmonic mean of the archived monthly `signup_payback_years` in each positive-value case.
- At α = 1, both payback fields are “never,” break-even is zero and the household share is blank in CSV and null in JSON.
- The check verified 144 grid rows, payment arithmetic, discounted payback thresholds and month-based risk. The expected pre-build failure for missing output and the passing check are retained in `.agent-scratch/program_a_python_before.log` and `.agent-scratch/program_a_python_after.log`, respectively.

Reproduce the outputs from the repository root.

```sh
/opt/anaconda3/bin/python3 vpp/analysis/program_a_python/program_a_py.py
```

See the [payment grid](program_a_py.csv) and [summary with source paths](program_a_py_summary.json).
