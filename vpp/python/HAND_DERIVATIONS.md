# Hand derivations for the Python tests (from SPEC v1.0.1 only)

Worked out before any model code was written. The pytest files use these numbers as their expected values.

## T4: two-period benchmark (SPEC §8)

One battery; no solar, no demand; e₀ = r = 0, E = 1 kWh, η_c = η_d = 0.95, P = 2 kW, q = p, λ = 0.

The condition is P ≥ max(E/η_c, η_d·E) = max(1.0526, 0.95) = 1.0526, so the power limit does not bind.

- **Hour 1** at price p₁: charge c₁ from the grid. The state of charge becomes e₁ = η_c·c₁ ≤ E, so the most it can buy is c₁ = E/η_c = 1.052632 kWh.
- **Hour 2** at price p₂: discharge x₂ and export it, with e₂ = e₁ − x₂/η_d ≥ 0. So x₂ ≤ η_d·e₁ = 0.95 kWh.
- **End of horizon:** e₂ ≥ e₀ = 0 holds.
- **Profit** = p₂·η_d·E − p₁·E/η_c, or 0 if that is negative (then do nothing). The LP cost is the negative of the profit.

| Case | p₁ | p₂ | Profit | Expected LP cost |
|---|---|---|---|---|
| a | 1.00 | 3.00 | 2.85 − 1.0526316 = **1.7973684** | −1.7973684 |
| b | 0.10 | 0.50 | 0.475 − 0.1052632 = **0.3697368** | −0.3697368 |
| c | 1.00 | 1.05 | 0.9975 − 1.0526316 < 0 → **0** | 0 |

## T5: S2 closed form at λ = 0 (SPEC v1.0.1 §8)

c_t = p_t·max(d − s, 0) − max(q_t, 0)·max(s − d, 0) if p_t ≥ 0, and c_t = p_t·d_t if p_t < 0.

Example: three hours, one household.

| t | d | s | p |
|---|---|---|---|
| 1 | 1 | 3 | 0.10 |
| 2 | 2 | 0 | 0.20 |
| 3 | 1 | 2 | −0.05 |

**α = 1**, so q = min(p, p) = p:
- t1: 0.10·0 − 0.10·2 = −0.20
- t2: 0.20·2 = 0.40
- t3 (p < 0): −0.05·1 = −0.05
- **Total = 0.15**

**α = 0.5**, so q = min(0.5p, p) = (0.05, 0.10, −0.05):
- t1: −0.05·2 = −0.10
- t2: 0.40
- t3: −0.05
- **Total = 0.25**

**α = 0**, so q = min(0, p) = (0, 0, −0.05): no exports are paid.
- t1: 0
- t2: 0.40
- t3: −0.05
- **Total = 0.35**

## T11: economic curtailment, hand example

One household, no battery (S2), one hour: d = 1, s = 3, p = −0.02, α = 1, so q = −0.02 ≤ 0 and export is forbidden.

The LP is paid to import (p < 0). It curtails all 3 kWh of solar and imports the 1 kWh of demand: cost = −0.02·1 = **−0.02**, export = 0, curtailed = 3. Using its own solar instead would cost 0, which is worse than −0.02.

## T12: value accounting, hand example (SPEC §5.4)

Inputs: cost(S3) = 100, cost(S4n) = 90, cost(S4) = 70, N = 2, T = 8760, β = 0.25, S_signup = 500.

- coordination value = 100 − 90 = **10**
- market-access value = 90 − 70 = **20**
- total value = 100 − 70 = **30** = 10 + 20 ✓
- v = 30 / 2 × 8760/8760 = **15** per household per year
- household payment per year = 0.25 · 15 = **3.75**
- aggregator margin per year = 0.75 · 15 = **11.25**; payment + margin = 15 = v ✓
- sign-up payback = 500 / 11.25 = **44.444…** years
- With costs (100, 100, 110), v = −5 ≤ 0, so the payback is **"never"**.
