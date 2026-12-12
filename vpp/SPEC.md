# VPP shared specification (v0 DRAFT, Dec 11, 2026)

**Status: draft. Freeze as v1.0 only after Ian reviews the energy assumptions (items marked [decide]).** Both implementations (R and Python) are built from this file and nothing else. Any change after the freeze gets a dated entry in the change log at the bottom, and both implementations are rerun.

## 1. Question

Under what conditions does aggregating household solar and battery resources create economic value, and does that value hold up when electricity markets turn extreme?

## 2. Scenarios

| Id | Households | Battery control |
|---|---|---|
| S1 | no solar, no battery | none |
| S2 | solar, no battery | none |
| S3 | solar + battery | each household optimizes its own cost |
| S4 | solar + battery | one operator (the VPP) optimizes the group's total cost |

Total installed solar and battery capacity are the same in S3 and S4.

## 3. Notation

Time: hours t = 1..T, Δt = 1 h. Households: i = 1..N.

| Symbol | Meaning | Unit | Default |
|---|---|---|---|
| p_t | wholesale day-ahead price | $/kWh (market $/MWh ÷ 1000) | data |
| q_t | price received for exported energy | $/kWh | [decide] p_t, or a fraction of p_t |
| d_{i,t} | household demand | kWh | synthetic, documented |
| s_{i,t} | household solar output | kWh | synthetic, documented |
| E_i | battery energy capacity | kWh | 10 |
| P_i | battery power limit | kW | 5 |
| η_c, η_d | charge / discharge efficiency | – | 0.95, 0.95 |
| r | minimum reserve, share of E_i | – | 0.20 |
| e_{i,0} | starting state of charge | kWh | 0.5 · E_i |
| λ | value of reducing the group's peak net import | $/kW per period | [decide] |
| N | households | – | 100 |

Decision variables (all ≥ 0): charge c_{i,t}, discharge x_{i,t}, state of charge e_{i,t}, grid import g⁺_{i,t}, grid export g⁻_{i,t}, and the peak variable K.

## 4. Constraints

For every i and t:

1. Energy balance: d_{i,t} + c_{i,t} − x_{i,t} − s_{i,t} = g⁺_{i,t} − g⁻_{i,t}
2. Battery dynamics: e_{i,t} = e_{i,t−1} + η_c · c_{i,t} − x_{i,t} / η_d
3. Capacity and reserve: r · E_i ≤ e_{i,t} ≤ E_i
4. Power: c_{i,t} ≤ P_i · Δt and x_{i,t} ≤ P_i · Δt
5. End of horizon: e_{i,T} ≥ e_{i,0} (no free energy from emptying the battery)

S1: E_i = 0 and s = 0. S2: E_i = 0. In S1 and S2 the model reduces to g⁺ − g⁻ = d − s.

## 5. Objectives

Energy cost of household i: C_i = Σ_t ( p_t · g⁺_{i,t} − q_t · g⁻_{i,t} )

- **S3 (independent):** each household solves min C_i + λ · K_i, where K_i ≥ g⁺_{i,t} − g⁻_{i,t} for all t (its own peak).
- **S4 (VPP):** one problem: min Σ_i C_i + λ · K, where K ≥ Σ_i ( g⁺_{i,t} − g⁻_{i,t} ) for all t (the group's peak).

All of this is a linear program.

**Where coordination value can come from.** If λ = 0 and there are no shared constraints, S4 splits into N separate S3 problems and gives exactly the same total cost. That is a required test (§8). Value appears only through terms that couple households. Candidates for Ian to review [decide]:

- (a) the aggregate peak term λ · K above;
- (b) a shared feeder limit: Σ_i (g⁺_{i,t} − g⁻_{i,t}) ≤ F for all t;
- (c) a minimum size to sell into a wholesale or ancillary market, which single households cannot reach;
- (d) diversity: households peak at different times, so the group's peak is lower than the sum of individual peaks.

**Simultaneous charge and discharge.** With η < 1 and positive prices this is never optimal. With negative prices it can be. Report it if it happens; do not hide it.

## 6. Risk layer (Taleb-inspired)

Three operating strategies, each optimized and then evaluated:

- **R1, expected cost:** S4 optimized against a price forecast (for example, the same weekday in the previous week).
- **R2, reserve:** R1 with a higher reserve r_high [decide, e.g. 0.4].
- **R3, downside-aware:** minimize the conditional value at risk (CVaR, the mean of the worst 5% of outcomes) of cost across M price scenarios, using the standard linear CVaR formulation (Rockafellar & Uryasev, 2000).

**Evaluation:** every plan is evaluated on *realized* prices, never on the forecast. Stress scenarios:

- price spikes scaled by k ∈ {1, 2, 5, 10} in the top-price hours;
- correlated demand shock: every household's demand × (1 + δ) in the same hours;
- solar output cut by 50% for a day;
- forecast error: plan on the forecast, pay realized prices.

**Metrics per strategy:** mean cost, CVaR 95% of cost, worst case, and the shape of the cost as the shock grows. Convexity check (fragility heuristic in the spirit of Taleb et al., 2012; verify the exact definition in the paper): H(k) = [f(k+Δ) + f(k−Δ)] / 2 − f(k). H > 0 for a cost curve means losses accelerate with the shock (fragile).

## 7. Data

- **Prices:** day-ahead hourly prices. **Primary market: San Francisco**, CAISO PG&E San Francisco sub-load aggregation point `SLAP_PGSF-APND` (OASIS). **Comparison market: New York City**, NYISO zone J (P-2A zonal LBMP). Both are downloaded for the same five months of 2026 (Apr, Jun, Jul, Aug, Oct); see `vpp/data/CANDIDATES.md`. Study and highlighted months [decide]. Record the URL, download date and a SHA-256 checksum of each raw file. Never edit raw files; cleaning code writes to a separate file.
- **Demand and solar:** synthetic profiles from a documented generator with a fixed random seed (daily shape + noise; solar zero at night). Each output is labelled "synthetic". OEDI profiles are optional, only if time allows.
- **Never:** invented prices, confidential employer data, customer data.

## 8. Acceptance tests (both implementations)

| # | Test | Pass if |
|---|---|---|
| T1 | Energy balance | \|d + c − x − s − (g⁺ − g⁻)\| ≤ 1e-6 kWh for every i, t |
| T2 | Battery limits | reserve, capacity and power never violated (tolerance 1e-6) |
| T3 | End of horizon | e_T ≥ e_0 for every battery |
| T4 | Two-period benchmark | one battery, no solar or demand, e_0 = r = 0, E = 1, P = 2 (so power does not bind), prices p₁ < p₂, q = p, λ = 0: profit = η_d · p₂ · E − p₁ · E / η_c when p₂ / p₁ > 1 / (η_c · η_d), else 0 |
| T5 | Zero storage | S3 with E = 0 equals S2 exactly |
| T6 | Separable case | λ = 0, no coupling: S4 total cost = sum of S3 costs (relative difference ≤ 1e-6) |
| T7 | Cross-language | R and Python objective values agree within 1e-6 relative, or 0.01 $ [decide] |
| T8 | No look-ahead | R1–R3 plans use only information available at planning time |
| T9 | Risk numbers | CVaR on a small hand-checked sample matches the R and Python code |
| T10 | Reproducibility | a clean run from raw data and code regenerates every published number |

**Stopping rules:**

- If S4 is not working by Sat night, fall back to a single battery (N = 1).
- If data is blocked, use labelled synthetic prices and keep the math.
- If the flagship is not validated by Mon, drop all stretch work.

## 9. Outputs (both implementations, same format)

`results/<lang>/<run_id>/`:

- `summary.csv`: scenario, strategy, stress, total_cost, peak_kW, cvar95, worst_case
- `dispatch.csv`: hourly, for a sample of households
- `tests.csv`: test_id, passed, detail
- `run.json`: inputs, seed, solver, solver version, wall time, git commit

## Change log

- 2026-12-11: v0 draft from the Part 2 design (`project/PART2_DESIGN.md`). Not frozen.
- 2026-12-11 (questions raised by the R build, for the v1.0 freeze):
  - **Q1, export price vs import price.** If q_t > p_t in any hour, the LP is unbounded (buy and sell the same energy without limit). Both implementations must reject such inputs. Note: with negative prices, q = share × p with share < 1 gives q > p, so the [decide] on q must say what happens in negative-price hours.
  - **Q2, peak floor.** If the group exports in every hour, K is negative and λK pays the group. Proposal: K ≥ 0.
- 2026-12-11 (from the Codex review of the R code; see `vpp/reviews/2026-12-11_codex_review_R.md`):
  - **Q3, T4 scope.** State T4 for 0 ≤ p₁ < p₂, use the profit coefficient (η_d·p₂ − p₁/η_c) instead of the price ratio, and require P ≥ max(E/η_c, η_d·E). With negative prices, same-hour cycling can earn money, so the ratio rule fails.
  - **Q4, peak billing and reporting.** K ≥ 0 is the billed peak (already in §3; Q2 is resolved that way in the R code). Decide whether `peak_kW` in outputs reports the billed peak or the raw signed maximum net import.
  - **Q5, peak charge in S1/S2 and the T5 comparison.** Decide whether baselines S1/S2 pay a peak charge (and as a group or per household), whether `total_cost` includes peak charges, and state that T5 compares energy costs at λ = 0.
  - **Q6, tariff wording.** Define the export price q for negative-price hours, and reword "never optimal" for simultaneous charge/discharge: it is feasible in the LP, can tie at q = 0, and is reported whenever it happens.
  - **Q7, zero-cost tolerance for T6/T7.** Use |a − b| ≤ max(abs_tol, rel_tol·|b|) and fix both values (R currently uses rel 1e-6, abs 1e-9).
- 2026-12-11: **Decision (Jhon): San Francisco (CAISO SLAP_PGSF-APND) is the primary market; NYC (NYISO zone J) is the comparison.** San Francisco has negative-price hours (88 in Apr, 38 in Jun 2026, per Codex's screening), so Q1/Q6 (export price in negative-price hours) must be settled before real runs. Codex's modeling recommendations, pending Jhon and Ian: `report/vpp_decisions_pending.md`.
