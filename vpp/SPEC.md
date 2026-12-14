# VPP shared specification (v1.0.1, frozen Dec 12, 2026)

**Status: v1.0.1, frozen on Dec 12, 2026 after Ian's review of the energy assumptions (see the change log; v1.0.1 corrects the T5 formula only).** Both implementations (R and Python) are built from this file and nothing else. Any change after the freeze gets a dated entry in the change log at the bottom, and both implementations are rerun. Two parameter values are still marked [verify]: they must be checked against a public source before any slide uses them, but they do not change the math.

## 1. Question

Under what conditions does aggregating household solar and battery resources create economic value, and does that value hold up when electricity markets turn extreme?

The model separates two things (Ian, Dec 12):

- **Value created:** what the group's solar and batteries earn or save at wholesale prices (§5).
- **Value shared:** what the households actually receive under a stated payment rule, applied after the optimization (§5.4). Real VPP programs pay households far less than the wholesale value of their energy.

## 2. Scenarios

| Id | Households | Battery control | Market access for exports |
|---|---|---|---|
| S1 | no solar, no battery | none | none (nothing to export) |
| S2 | solar, no battery | none | individual: q^ind |
| S3 | solar + battery | each household optimizes its own cost | individual: q^ind |
| S4 | solar + battery | one operator (the VPP) optimizes the group's total cost | wholesale: q^vpp = p |
| S4n | solar + battery | one operator optimizes the group | individual: q^ind (diagnostic: coordination without market access) |

Total installed solar and battery capacity are the same in S3, S4 and S4n.

**Why grouping matters (the coupling mechanism, Ian, Dec 12).** The CAISO wholesale energy market and the resource adequacy (RA) market only accept bids above a minimum size, B_min, much larger than one household can offer. A single household cannot sell into these markets; a group of N households, whose combined battery power exceeds B_min, can. In the model this is **market access**: S4 exports at the wholesale price, S2/S3 at the individual export price q^ind. S4n isolates the rest of the coordination value (peak charge, feeder limit), so that

- coordination value = cost(S3) − cost(S4n)
- market-access value = cost(S4n) − cost(S4)
- total VPP value = cost(S3) − cost(S4) = the sum of the two.

## 3. Notation

Time: hours t = 1..T, Δt = 1 h. Households: i = 1..N.

| Symbol | Meaning | Unit | Default |
|---|---|---|---|
| p_t | wholesale day-ahead price, paid for imports in every scenario | $/kWh (market $/MWh ÷ 1000) | data |
| q^vpp_t | export price for the VPP (S4) | $/kWh | p_t |
| q^ind_t | export price for a household on its own (S2, S3, S4n) | $/kWh | min(α · p_t, p_t) |
| α | share of the wholesale price a household gets on its own | – | 0 (no market access); sensitivity α ∈ {0.5, 1} |
| d_{i,t} | household demand | kWh | synthetic, documented |
| s_{i,t} | household solar output | kWh | synthetic, documented |
| E_i | battery energy capacity | kWh | 10 (low end of the market, so estimates are conservative) |
| P_i | battery power limit | kW | 5 |
| η_c, η_d | charge / discharge efficiency | – | 0.95, 0.95 |
| r | minimum reserve, share of E_i | – | 0.20 |
| e_{i,0} | starting state of charge | kWh | 0.5 · E_i |
| λ | charge on the billed peak net import, per run horizon | $/kW | 0 in all headline runs (secondary sensitivity only) |
| B_min | minimum bid size to sell into the CAISO energy / RA markets | kW | 100 [verify: CAISO source] |
| N | households | – | 100 |
| S_signup | one-time sign-up payment to each household | $ | 500 [verify: Ian's utility program, public source] |
| β | share of the VPP value passed on to households | – | 0; sensitivity β ∈ {0.25, 0.5} |

**Battery sensitivity:** one larger-battery run with E = 13.5 kWh, P = 11.5 kW (a Tesla Powerwall 3; 11.5 kW per Ian, 13.5 kWh [verify]). Market range per Ian: 10–15 kWh, 5–15 kW.

Decision variables (all ≥ 0): charge c_{i,t}, discharge x_{i,t}, state of charge e_{i,t}, grid import g⁺_{i,t}, grid export g⁻_{i,t}, curtailed solar u_{i,t}, and the peak variables K (S4, S4n) or K_i (S1–S3).

## 4. Constraints

For every i and t:

1. Energy balance: d_{i,t} + c_{i,t} − x_{i,t} − (s_{i,t} − u_{i,t}) = g⁺_{i,t} − g⁻_{i,t}
2. Battery dynamics: e_{i,t} = e_{i,t−1} + η_c · c_{i,t} − x_{i,t} / η_d
3. Capacity and reserve: r · E_i ≤ e_{i,t} ≤ E_i (for t = 1..T; e_{i,0} is given and only needs 0 ≤ e_{i,0} ≤ E_i)
4. Power: c_{i,t} ≤ P_i · Δt and x_{i,t} ≤ P_i · Δt; a battery with E_i = 0 has c = x = 0
5. End of horizon: e_{i,T} ≥ e_{i,0} (no free energy from emptying the battery)
6. Curtailment: 0 ≤ u_{i,t} ≤ s_{i,t} (solar can always be switched off)
7. **Economic curtailment:** g⁻_{i,t} = 0 in every hour where the scenario's export price q_t ≤ 0. Exporting only happens when it is paid. In negative-price hours the VPP stops delivering, as power purchase agreements and VPP programs do (Ian, Dec 12); surplus solar is curtailed or stored instead.
8. Input rule: q_t ≤ p_t in every hour, otherwise the LP is unbounded (buy and sell the same energy without limit). Both implementations reject inputs that break it. Both export rules above satisfy it.
9. S4 precondition: Σ_i P_i ≥ B_min (the group can reach the minimum bid). Otherwise S4 is not defined and the run stops with an error.

S1: E_i = 0 and s = 0. S2: E_i = 0.

## 5. Objectives

Energy cost of household i: C_i = Σ_t ( p_t · g⁺_{i,t} − q_t · g⁻_{i,t} ), with q = q^ind or q^vpp as in §2.

- **S1, S2, S3 (independent):** each household solves min C_i + λ · K_i, where K_i ≥ 0 and K_i ≥ g⁺_{i,t} − g⁻_{i,t} for all t (its own peak).
- **S4, S4n (VPP):** one problem: min Σ_i C_i + λ · K, where K ≥ 0 and K ≥ Σ_i ( g⁺_{i,t} − g⁻_{i,t} ) for all t (the group's peak).

All of this is a linear program.

### 5.1 Costs reported

- `energy_cost` = Σ_i C_i
- `peak_cost` = λ · Σ_i K_i (S1–S3) or λ · K (S4, S4n), using the billed peaks (never negative)
- `total_cost` = energy_cost + peak_cost (the realized objective)
- `peak_kW` = the largest hourly net import of the whole group, max_t Σ_i (g⁺ − g⁻), unclipped (it can be negative if the group exports in every hour). The billed peak is max(0, peak_kW) for the group.

### 5.2 Where coordination value can come from

If λ = 0, there is no feeder limit and every household faces the same export price, S4n splits into N separate S3 problems and gives exactly the same total cost (test T6). Value appears only through:

- (a) **market access** (the main mechanism, §2): S4 sells at p_t, households alone at q^ind_t;
- (b) the aggregate peak term λ · K (secondary sensitivity, λ = 0 in headline runs);
- (c) a shared feeder limit Σ_i (g⁺_{i,t} − g⁻_{i,t}) ≤ F for all t (optional, off by default).

**Minimum bid inside the LP.** A true minimum bid is all-or-nothing (export 0 or at least B_min), which needs integer variables. v1.0 keeps the LP: it only requires the group to be able to reach B_min (§4.9) and **reports** the number of hours in which the group exports more than 0 but less than B_min. These hours are a known simplification, never hidden.

### 5.3 Simultaneous charge and discharge

It is feasible in the LP. With positive prices and η < 1 it never pays, but it can pay at negative import prices (burning paid-for energy through losses), and it can tie. It is allowed, counted and reported in every run; never hidden.

### 5.4 Value shared with households (accounting after the optimization)

For each run, with H = T hours:

- VPP value per household per year: v = [cost(S3) − cost(S4)] / N × 8760 / T (an annualized sample, labelled as such)
- Household payment per year: β · v, plus the one-time S_signup
- Aggregator margin per year: (1 − β) · v
- Sign-up payback: S_signup / ((1 − β) · v) years (years of aggregator margin needed to recover the sign-up payment; "never" if v ≤ 0)

The payment rule never enters the optimization: the VPP dispatches to maximize total value, and the split is reported next to it.

## 6. Risk layer (Taleb-inspired)

Three operating strategies, each optimized and then evaluated:

- **R1, expected cost:** S4 optimized against a price forecast: the price in the same hour of the same weekday one week earlier. The first 7 days of each month have no forecast and are left out of the risk comparison (the downloaded months are not consecutive).
- **R2, reserve:** R1 with a higher reserve r_high = 0.40.
- **R3, downside-aware (stretch):** minimize the conditional value at risk (CVaR, the mean of the worst 5% of outcomes) of cost across M price scenarios, using the standard linear CVaR formulation (Rockafellar & Uryasev, 2000). Scenario construction is specified in v1.1, only if R1, R2 and T9 pass first.

**Evaluation:** every plan is evaluated on *realized* prices, never on the forecast, over the same hours for every strategy. Stress scenarios:

- price spikes scaled by k ∈ {1, 2, 5, 10} in the top-price hours;
- correlated demand shock: every household's demand × (1 + δ) in the same hours;
- solar output cut by 50% for a day;
- forecast error: plan on the forecast, pay realized prices.

**Metrics per strategy:** mean cost, CVaR 95% of cost, worst case, and the shape of the cost as the shock grows. Convexity check (fragility heuristic in the spirit of Taleb et al., 2012; verify the exact definition in the paper): H(k) = [f(k+Δ) + f(k−Δ)] / 2 − f(k). H > 0 for a cost curve means losses accelerate with the shock (fragile).

## 7. Data

- **Prices:** day-ahead hourly prices. **Primary market: San Francisco**, CAISO PG&E San Francisco sub-load aggregation point `SLAP_PGSF-APND` (OASIS). **Comparison market: New York City**, NYISO zone J (P-2A zonal LBMP). Both are downloaded for the same five months of 2026; see `vpp/data/CANDIDATES.md`. **Study months:** all five (Apr, Jun, Jul, Aug, Oct 2026) are the baseline. **Highlighted:** SF April (negative prices), SF October (spikes) and NYC July (spikes); both markets are shown in each highlighted month. Record the URL, download date and a SHA-256 checksum of each raw file. Never edit raw files; cleaning code writes to a separate file.
- **Demand and solar:** synthetic profiles from a documented generator with a fixed random seed (daily shape + noise; solar zero at night). Each output is labelled "synthetic". OEDI profiles are optional, only if time allows.
- **Never:** invented prices, confidential employer data, customer data.

## 8. Acceptance tests (both implementations)

Tolerance rule wherever two numbers are compared: |a − b| ≤ max(abs_tol, rel_tol · |b|).

| # | Test | Pass if |
|---|---|---|
| T1 | Energy balance | \|d + c − x − (s − u) − (g⁺ − g⁻)\| ≤ 1e-6 kWh for every i, t |
| T2 | Battery and curtailment limits | reserve, capacity, power and 0 ≤ u ≤ s never violated (tolerance 1e-6) |
| T3 | End of horizon | e_T ≥ e_0 for every battery |
| T4 | Two-period benchmark | one battery, no solar or demand, e_0 = r = 0, E = 1, P ≥ max(E/η_c, η_d·E) (power does not bind), prices 0 ≤ p₁ < p₂, q = p, λ = 0: profit = max(0, η_d · p₂ · E − p₁ · E / η_c) |
| T5 | Zero storage | S3 with E = 0 equals S2 exactly (total cost; same α, same λ); S2 at λ = 0 equals its closed form Σ_t c_t, where c_t = p_t · max(d − s, 0) − max(q_t, 0) · max(s − d, 0) if p_t ≥ 0, and c_t = p_t · d_t if p_t < 0 (all solar curtailed, all demand imported, nothing exported) |
| T6 | Separable case | λ = 0, no feeder limit: S4n total cost = sum of S3 costs (rel_tol 1e-6, abs_tol 1e-9) |
| T7 | Cross-language | R and Python `total_cost` agree for every scenario (rel_tol 1e-6, abs_tol 1e-4 $). Hourly dispatch may differ (an LP can have several optimal plans), so only costs are compared |
| T8 | No look-ahead | R1–R3 plans use only information available at planning time |
| T9 | Risk numbers | CVaR on a small hand-checked sample matches the R and Python code |
| T10 | Reproducibility | a clean run from raw data and code regenerates every published number |
| T11 | Economic curtailment | g⁻ = 0 (≤ 1e-9) in every hour with q_t ≤ 0, in every scenario; a hand example with a negative-price hour curtails surplus solar instead of exporting |
| T12 | Value accounting | on a hand example, household payment + aggregator margin = VPP value, and the decomposition coordination + market access = total value holds exactly |

**Stopping rules:**

- If S4 is not working by Sat night, fall back to a single battery (N = 1).
- If data is blocked, use labelled synthetic prices and keep the math.
- If the flagship is not validated by Mon, drop all stretch work.

## 9. Outputs (both implementations, same format)

`results/<lang>/<run_id>/`:

- `summary.csv`: scenario, strategy, stress, total_cost, energy_cost, peak_cost, peak_kW, export_kWh, curtailed_kWh, simultaneous_hours, below_min_bid_hours, cvar95, worst_case
- `value.csv`: N, hours, alpha, beta, signup, coordination_value, market_access_value, total_value, value_per_household_year, household_payment_year, aggregator_margin_year, signup_payback_years
- `dispatch.csv`: hourly, for a sample of households (includes curtailed solar)
- `tests.csv`: test_id, scenario, passed, detail
- `run.json`: inputs, seed, solver, solver version, wall time, git commit, spec version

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
- 2026-12-12: **v1.0 frozen** (Jhon, after Ian's answers of Dec 12). Changes from v0:
  - **Value created vs value shared (Ian).** Households in real VPP programs get far less than wholesale (for example a one-time $500 sign-up and little after). The LP measures value created at wholesale prices; the household payment is a separate rule applied after the run (§5.4: S_signup, β).
  - **Negative prices (Ian).** VPPs stop delivering when prices are negative (economic curtailment). New variable u (curtailed solar, §4.6) and rule §4.7: no export in hours with q_t ≤ 0. The VPP export price stays q^vpp = p.
  - **Coupling mechanism (Ian).** Grouping matters because CAISO energy and RA markets require a minimum bid (B_min, about 100 kW) that no single household reaches. Main mechanism = market access (S4 at p, households alone at q^ind = min(α·p, p), α = 0 by default). New diagnostic scenario S4n splits the value into coordination and market access. The peak charge λ becomes a secondary sensitivity (λ = 0 in headline runs).
  - **Battery (Ian).** Defaults kept (10 kWh, 5 kW, 95%/95%, 20% reserve), now described as the low end of the market; one larger-battery sensitivity (13.5 kWh, 11.5 kW).
  - **Months (Ian: fine).** All five as the baseline; highlight SF April, SF October, NYC July.
  - **Q1** resolved by §4.7–§4.8 (both export rules satisfy q ≤ p). **Q2** K ≥ 0 kept. **Q3** T4 restated as proposed. **Q4** `peak_kW` = raw signed group maximum, billed peak = max(0, ·), `peak_cost` reported separately. **Q5** S1–S3 pay individual peak charges, S4/S4n the group's; `total_cost` includes peak charges. **Q6** §4.7 and §5.3. **Q7** tolerance rule fixed in §8 (T6: rel 1e-6, abs 1e-9; T7: rel 1e-6, abs 1e-4 $).
  - **Risk.** R1 forecast = same hour one week earlier, first 7 days of each month left out; R2 reserve 0.40; R3 (CVaR) is stretch, specified in v1.1 only if time allows.
  - **New tests** T11 (economic curtailment) and T12 (value accounting). New outputs: `value.csv` and extra `summary.csv` columns.
  - **[verify] before slides:** B_min = 100 kW (CAISO rule) and S_signup = $500 (Ian's utility, public source); Powerwall 3 capacity 13.5 kWh.
- 2026-12-12: **v1.0.1** (Jhon). T5's closed form for S2 was wrong in negative-price hours: there the LP curtails all solar and imports all demand, because it is paid to import (cost p_t · d_t), while the old formula assumed the household uses its own solar first. Found by Codex in the parallel real-price build and confirmed with the T11 hand example (LP −0.10 $, old formula −0.08 $). The model is unchanged; only the test formula changes. The synthetic test prices are never negative, which is why the R tests passed. R test added for the negative-price case.
- 2026-12-12 (Ian): **[verify] items checked** (sources in `vpp/SOURCES_CHECK.md`, Dec 12 section). The math is unchanged.
  - **B_min = 100 kW: confirmed.** CAISO tariff §4.17.5.1: "A Distributed Energy Resource Aggregation will be no smaller than 100kW." NYISO Manual 38 §2.2.2 (Oct 2026): 100 kW minimum offer per transaction and per response type; each DER at least 10 kW (Services Tariff §4.1.10). Our 5 kW batteries alone would not qualify in NYISO.
  - **S_signup = $500: confirmed** as the upfront payment of the Sunrun / Ava Community Energy *Resilient Home* program: "a $500 Visa Gift Card upfront" ([sunrun.com/resilient-home](https://www.sunrun.com/resilient-home); terms v1.2.2026). The program runs 10 years from Jan 1, 2023 and dispatches weekdays 5–9 PM down to a 20% reserve. Participants keep their net metering credits "in addition to" the reward. The program is closed to new enrollments.
  - Still open: Powerwall 3 capacity 13.5 kWh.
- 2026-12-12 (Ian): **v1.1 PROPOSED, not frozen. Pending Jhon.** Full text: `vpp/PROPOSAL_v1.1.md`. Summary:
  - **Why.** In California, VPP payments stack on top of the Net Billing Tariff (NBT) export credit instead of replacing it. PG&E's 2026 hourly NBT credits average 1.4× the SF wholesale price in solar hours and 5.9× in evening hours over the five study months. So α = 0 misstates what a household earns on its own. Wholesale market access cannot stack with NBT for the same energy: CAISO tariff §4.17.3(g) bars double compensation with retail programs.
  - **Change.** New `nbt` tariff mode for San Francisco: import at PG&E E-ELEC retail r_t, export at the hourly NBT credit, clamped to min(q, r) so the LP stays bounded. An unclamped upper bound is also reported. 186 clamped hours, all in August.
  - **Model VPP program (Ian, Dec 13).** VPPs pay in different ways (per event, upfront, recurring), so we define one program that fits our sample instead of copying a company's program. **S5, modeled on PG&E ELRP sub-group A.4 (VPP aggregators; PG&E terms of Feb 15, 2026):** one aggregator, N = 100 × 5 kW = 500 kW (the A.4 minimum). Events are 3-h blocks, 18:00–20:59, May–Oct. Event days come from CAISO's Grid Emergencies History Report: 2026 had no EEA or Flex Alert, and RMO on Oct 5–8 (the only notices in our sample months). Three cases: strict EEA (0 h), base = Oct 5–8 (12 h; it fits the A.4 20-h minimum dispatch, which in 2024 meant 7 events / 20 h with one EEA Watch), cap 39 h. It pays π = $2/kWh of net event load reduction against the household's own S3 plan; no penalty. Not PSPS: ELRP triggers are CAISO Energy Emergency Alerts, while PSPS are outages in which batteries cannot export. S_signup = $0 in the base case with a $500 sensitivity; recurring payment A = 0; reserve 20%; the household keeps its NBT credit. Sunrun/Ava ($500), CalReady and SMUD are reference points only. v1.0.1 S1–S4n stay as the `wholesale` mode, needed for T7 and for NYC.
  - **Q10** resolved for California by the NBT schedule. α stays only in wholesale mode.
  - **Q8 (proposed, Ian to confirm):** keep the LP and state it as a limitation. Cycling at negative prices remains only in wholesale mode, since `nbt` households import at r > 0.
  - **New tests** T5′, T13–T16.
  - **S_signup:** the $500 verified above is one program's figure (Sunrun/Ava). Under v1.1 it becomes a sensitivity, not a default.
- 2026-12-13: **Decision Q8 (Ian): keep the LP and state same-hour cycling as a limitation, with its size measured (option B).** Same-hour charge and discharge at negative prices stays allowed (§5.3), and the math is unchanged. Measured on the Python runs (`vpp/python/q8_cycling.py`, `vpp/results/python/20261213T090325Z_q8_cycling/`):
  - Negative prices occur only in SF April (88 h) and June (38 h).
  - In those hours the cost is identical in S3, S4n and S4, so they add $0 to the VPP value.
  - Upper bound on the cycling artifact: $14.40 (April) and $8.03 (June) per month for 100 households; at most 3% of the S3 − S4 value at α = 0 or 0.5, and $0 elsewhere.
  - It does inflate cost **levels**: up to 31% of the S3 cost in SF April at α = 0. SF April and June cost levels are not quoted on their own.
  - In about 6% of cycling household-hours the bound is approximate (netting is not feasible without changing the battery schedule).
  - The exact one-mode constraint (option C) is a post-talk extension. Under the proposed v1.1 (`nbt` mode) households import at retail r > 0, so cycling does not arise there. To be confirmed on the R side at T7.
- 2026-12-13 (Ian): **[verify] Powerwall 3 resolved** (Tesla US datasheet, `vpp/SOURCES_CHECK.md`): 13.5 kWh nominal and 11.5 kW AC continuous output are confirmed, as is round-trip efficiency of 89% (ours: 0.95 × 0.95 = 0.9025). **Open for Jhon:** the datasheet limits continuous *charging* to 5 kW (8 kW with expansion units). The SPEC's single P = 11.5 kW therefore overstates charging in the sensitivity. The sensitivity was run as specified, for comparability. A separate charge limit (P_c = 5, P_d = 11.5) would be a v1.1 change for both builds.
- 2026-12-14 (Ian and Jhon): **Market access proposal (`vpp/PROPOSAL_market_access.md`), decisions.** (1) Program A (upfront incentive) uses the v1.0.1 baseline (export paid α × wholesale); net billing waits for Program B. (2) A combined A + B case is next work. (3) Program A is computed tonight from existing runs, on both sides as a second cross-check; it goes in as a backup slide and a story-page section. Program B (S5) after the talk. The main talk stays on v1.0.1. (4) Headline: "In our energy-only setting, coordinating batteries creates no value on its own; access to markets a single household cannot reach creates all of it." (5) Discounting: a plain 10-year sum is the base case; 3% and 7% are a sensitivity, labelled as our assumptions. No change to the v1.0.1 math. Python outputs: `vpp/python/program_a.py`, `vpp/results/python/20261214T224736Z_program_A/`.
