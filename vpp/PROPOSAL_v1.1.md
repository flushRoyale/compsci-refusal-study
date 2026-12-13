# Proposal for SPEC v1.1: our model VPP program, on top of net billing (California)

**From Ian, Dec 12–13, 2026, for Jhon to review. Not frozen. `SPEC.md` v1.0.1 stays in force until we both agree.**

## The point in one paragraph

In California a household with solar and a battery is already paid for its exports under the Net Billing Tariff (NBT), whether or not it joins a VPP. VPP payments come **on top of** that credit. VPP programs are not all alike. They pay per kWh delivered in events, through a one-time enrollment payment, through recurring or seasonal rewards, or through a mix ([overview](https://cainitiative.com/blog/how-vpp-payments-work-what-california-homeowners-earn)). So v1.1 does not copy one company's program. It **defines one model VPP program that fits our sample** (synthetic PG&E-territory households in San Francisco, 2026 prices) and states every term. Real programs are shown as reference points next to it, not as inputs.

## Our sample, and why it decides the program

| Sample feature | Value | What it implies |
|---|---|---|
| Where | San Francisco, CAISO `SLAP_PGSF-APND`, PG&E distribution territory | Programs open to PG&E customers. Most SF households buy generation from CleanPowerSF (a CCA) |
| When | Apr, Jun, Jul, Aug, Oct 2026 | Four of the five months are in the May–Oct summer event season |
| Who | N = 100 synthetic households on NBT, solar + 10 kWh / 5 kW battery, 20% reserve | Existing customers already on NBT; no new installation decision in the model |
| Tariff | PG&E E-ELEC import, NBT 2026-vintage export credit | VPP pay is measured on top of this bill |

**Programs we considered for this sample:**

| Program (example) | How it pays | Open to our sample in 2026? | Use in the model |
|---|---|---|---|
| **ELRP sub-group A.4, Virtual Power Plant Aggregators** (e.g., Tesla VPP with PG&E) | $2/kWh for incremental load reduction in events; May–Oct, 4–9 PM, events of 1–3 h, at most 60 h/yr, at least 20 h/yr dispatched | **Yes.** It covers storage paired with NEM solar for residential customers, "bundled or unbundled" (so CleanPowerSF customers too), in PG&E territory. The VPP needs ≥ 500 kW of storage: our 100 × 5 kW is exactly 500 kW. Runs until Oct 31, 2027 | **Basis of the model program** |
| ELRP A.6, Power Saver Rewards (residential, no battery needed) | $1/kWh | **No: ended Dec 31, 2025** (CPUC: sunset "at the conclusion of the 2025 ELRP program year"). No A.6 events were called in 2024 | Not used |
| DSGS (CEC, statewide) | ~$2/kWh per event or a capacity payment | Per-event option suspended for 2026; storage option largely closed | Not used |
| Sunrun / Ava *Resilient Home* | One-time $500 upfront + weekday 5–9 PM dispatch | No: East Bay (Ava territory), closed to new enrollment | Reference point for the upfront payment |
| Sunrun *CalReady* | Seasonal reward + bill credit, May 1–Oct 31, 20% reserve | Sunrun customers only; amounts not published | Reference point (shows the 20% reserve is typical) |
| SMUD *My Energy Optimizer Partner+* | Up to $5,400 upfront + ~$440/yr per unit | No: Sacramento only | Reference point for how far upfront pay can go |

## Our model VPP program (the definition for the experiment)

| Term | Model value | Basis |
|---|---|---|
| Who runs it | One aggregator dispatches all N = 100 batteries in events (500 kW of storage, the A.4 minimum) | ELRP A.4 terms §1.1.4 |
| Event season and window | May 1–Oct 31, any day, 16:00–20:59 | ELRP terms §2.1 |
| Event length | **3-hour blocks**, 18:00–20:59 | A.4 maximum is 3 h. Five of the seven 2024 A.4 events were 3-h blocks and the rest within 5–9 PM; we use 6–9 PM as the typical window |
| Event hours per year | **H_ev = 20 (base)**, sensitivity 60 | 20 h = the A.4 minimum dispatch (terms §2.3), and exactly the 2024 record: 7 events, 20 h. 60 h = the annual cap |
| Which days are events | **The days CAISO publicly flagged grid stress in 2026, from its Grid Emergencies History Report.** Known a day ahead | ELRP is triggered by CAISO Energy Emergency Alerts (Operating Procedure 4420), plus extra A.4 triggers for forecast grid stress (terms §2.2). PG&E's actual 2026 A.4 dates are not public |
| Payment per kWh π | **$2.00 per kWh** of incremental load reduction, exports included, netted across the hours of each event | ELRP terms §3.1–3.2, §3.2.1.5 (A.4) |
| Upfront payment S_signup | **$0** in the base case; sensitivity $500 (Resilient Home example) | Event-based PG&E programs have none; it is a transfer and never changes dispatch |
| Recurring payment A | **$0** in the base case | None in the event-based PG&E programs; SMUD-type payments are out of scope |
| Reserve | 20% of E (kept from v1.0.1) | Same as CalReady and Resilient Home |
| Penalty for not delivering | None | ELRP terms §3: "entirely voluntary, and no financial penalties" |
| Stacking | The household keeps its NBT export credit on every kWh it exports, events included | Programs say so (Sunrun: NEM credit "in addition to your upfront reward") |
| Wholesale (CAISO) sales | **Not combined** with the program | CAISO tariff §4.17.3(g) bars double pay for services also paid in retail programs |

**The 2026 event calendar, from CAISO's public record.** CAISO's [Grid Emergencies History Report](https://www.caiso.com/documents/grid-emergencies-history-report-1998-to-present.pdf) (revised Oct 9, 2026) lists every Flex Alert, Restricted Maintenance Operations (RMO) day, transmission emergency and Energy Emergency Alert (EEA).

- **2026 so far:** **no** EEA Watch, no EEA 1–3, no Flex Alert, no transmission emergency. There were six RMO days: Sep 9 (Southern California only), Sep 10, and Oct 5–8 (whole CAISO grid). RMO means CAISO postpones planned maintenance because it expects a tight grid.
- **In our sample months** (Jun, Jul, Aug, Oct): Oct 5, 6, 7 and 8. September is not in our data.
- **Prices agree:** of the 123 in-season evenings in our SF data (18:00–20:59 average), Oct 5, 6 and 7 are the three most expensive ($200, $167 and $136/MWh) and Oct 8 is 9th ($102/MWh).
- The report was revised Oct 9, so Oct 10–31 is not covered. The 90-day notification history page loads only in a browser.

| Case | Event days in our sample | Event hours | Rule |
|---|---|---|---|
| **Strict trigger** | none | 0 | Only CAISO EEAs count; 2026 had none |
| **Base** | Oct 5, 6, 7, 8 | 12 (4 × 3 h, 18:00–20:59) | CAISO RMO days, the public sign of expected grid stress |
| **Cap** | the 4 RMO days + the next-highest-price in-season evenings | 39 (13 × 3 h) | 60 h/yr scaled to our sample (123 of 184 season days) |

**Why the base case is not "EEA only".** In 2024 the CAISO report lists one EEA Watch (Jul 24), yet PG&E called seven A.4 events. Most A.4 events come from the 20-hour minimum dispatch, not from emergencies. Of the seven 2024 A.4 days, three fall on CAISO notice days (Jul 11, Jul 24, Sep 6). So the minimum dispatch is real even in a calm year like 2026. Twelve hours in our sample fits it: the remaining 8 of PG&E's 20 h would fall on days outside our data, such as Sep 10.

**The 2024 record we calibrate to** (PG&E 2024 ELRP evaluation, Table 3-9):
- **Events:** Jul 10, Jul 11 and Jul 24, 6–9 PM; Sep 4, 5 and 6, 5–8 PM; Sep 9, 6–8 PM.
- **Size:** about 6,700 sites, 3.0–4.5 kW average reduction per site.
- **Behavior around events:** the evaluation reports that batteries hold their charge before the event and recharge from the grid after it. Our LP should show the same thing; this is a check, not an input.

**Why not PSPS announcements.** Public Safety Power Shutoffs are wildfire-prevention outages. While the power is off, the battery runs disconnected from the grid and cannot export (Sunrun's terms say so too). ELRP events are triggered by CAISO grid emergencies, which is a different public record. PSPS would matter for a separate question, the backup value of the 20% reserve, which is out of scope.

## Scenarios

| Id | Households | Import | Export | Battery | VPP |
|---|---|---|---|---|---|
| S1 | no solar, no battery | retail r_t (E-ELEC) | – | – | – |
| S2 | solar | r_t | NBT credit q^nbt_t | – | – |
| S3 | solar + battery | r_t | q^nbt_t | each household minimizes its own bill | none (the **baseline household**) |
| **S5** | solar + battery | r_t | q^nbt_t | the aggregator dispatches in event hours | **our model program** |
| S4, S4n | as v1.0.1 | p_t | p_t / q^ind | as v1.0.1 | wholesale route, kept as the **alternative** to NBT (`wholesale` mode), and for NYC |

**What the program adds for a household** (sample values annualized; event pay over the season by 184/123, bills by 8760/T):

- bill change = cost(S5 without payments) − cost(S3) (≥ 0: extra discharge can only cost bill savings)
- program pay = π · Σ y + S_signup/10 + A
- **value added = program pay − bill change**, ≥ 0 when S_signup = A = 0, because S5 can copy S3 and earn nothing.

We also report **how much of the event discharge would have happened anyway** under NBT: Σ x^S3 in event hours vs Σ x^S5. NBT already pays up to $1.19/kWh on summer evenings, so the program pays $2/kWh only for the extra. That share is a finding in itself.

## Math changes (only what differs from v1.0.1)

1. **Two tariff modes:** `wholesale` (v1.0.1 unchanged) and `nbt` (import r_t, export q^nbt_t). S1–S3 run in both modes, S5 in `nbt` only, S4/S4n in `wholesale` only.
2. **Retail r_t:** PG&E E-ELEC total bundled $/kWh, effective Aug 28, 2026.

   | Season | Peak 4–9 PM | Part-peak 3–4 PM and 9 PM–12 AM | Off-peak |
   |---|---|---|---|
   | Summer (Jun 1–Sep 30) | 0.55214 | 0.39026 | 0.33358 |
   | Winter (Oct 1–May 31) | 0.32063 | 0.29854 | 0.28468 |

   The fixed base services charge is left out; it does not change decisions or values.
3. **Export clamp:** q^eff_t = min(q^nbt_t, r_t), so the LP stays bounded. 186 hours are clamped, all in August, 17:00–22:59, with a mean gap of $0.52/kWh. Also report an upper bound without the clamp: in hours with q > r, no grid charging and g⁺_t ≤ d_t. August results are given as a range.
4. **S5 program payment.** Run S3 first and store each household's net import n^S3_{i,t} = g⁺ − g⁻.
   - For each event k (a set of hours H_k), add y_{i,k} with 0 ≤ y_{i,k} ≤ Σ_{t∈H_k} (n^S3_{i,t} − n_{i,t}). This is the reduction netted across the event's hours, exports included; a negative total pays 0, since there are no penalties.
   - Subtract π · Σ y in the objective. No other change; the reserve stays at r·E.
   - **Baseline difference:** ELRP measures against past days (highest 5 of the previous 10 weekdays, adjusted, terms §3.2.1.1). We measure against the household's own optimal plan without the program, which is the true counterfactual. This is labelled as a simplification.
5. **Economic curtailment (§4.7)** is unchanged. It almost never binds, because q^nbt > 0 in every hour.
6. **NYC:** NBT is California-only, so NYC stays in `wholesale` mode.

## What happens to Q8 and Q10

- **Q10 (α):** replaced in California by the actual hourly NBT schedule. α remains only in the wholesale-mode S4n diagnostic and for NYC.
- **Q8 (negative prices):** in `nbt` mode households import at r > 0, so cycling at negative prices disappears in S1–S3 and S5. It remains only in the wholesale-mode runs. Proposed for those: keep the model and state it as a limitation (Jhon's suggestion; Ian to confirm).

## Tests to add or change

| # | Test |
|---|---|
| T5′ | In `nbt` mode, S2's closed form uses r_t and q^eff_t |
| T13 | Clamp: q^eff ≤ r in every hour; clamped-hour count matches the input files (186, August) |
| T14 | Nesting: S5 with π = 0, or with H_ev = 0, equals S3 (rel 1e-6) |
| T15 | Event accounting: payment = π·Σy; y ≤ the net event reduction vs S3 for every event; value added ≥ 0 when S_signup = A = 0 |
| T16 | Event calendar: base = Oct 5–8, 2026 (CAISO RMO days), 3 h each, 18:00–20:59; strict = none; cap = 13 events; none in April |
| T7 | Cross-language comparison extended to S5 |

## Data to add (public, with checksums as in `vpp/data/raw/SOURCES.md`)

- **PG&E Solar Billing Plan export rates:** [pge.com/EECvalues](https://www.pge.com/EECvalues), file `PG&E NBT EEC Values 2026 Vintage.csv`. Generation + delivery, hourly, in UTC.
- **PG&E Schedule E-ELEC:** [tariff PDF](https://www.pge.com/tariffs/assets/pdf/tariffbook/ELEC_SCHEDS_E-ELEC.pdf).

## Evidence behind the switch (sources in `vpp/SOURCES_CHECK.md`, Dec 12 section)

- **NBT credits vs SF wholesale, 5 study months:** 1.37× in solar hours (10:00–15:59), 5.9× in evening hours (16:00–20:59), 12.9× on August evenings. The credit ranges from $0.00002 to $1.19/kWh and is never negative. The ACC Plus adder for 2026 applicants is $0.0088/kWh.
- **The wholesale route excludes NBT** for the same energy: CAISO §4.17.3(g).

## Cost and plan

- **Python (Ian):** not started yet, so it is built with both modes. Wholesale mode is needed for T7 against the existing R results.
- **R:** the same additions, built by an agent in its own worktree from this file only, without access to the Python code. Jhon decides who runs it.
- **If v1.1 is not validated by Mon night:** present v1.0.1, and show the program definition and the NBT comparison as backup slides.

## Open items

1. **CleanPowerSF export rate:** A.4 is open to CCA ("unbundled") customers, and CleanPowerSF lists ELRP A.4 among programs that can't be combined with its Hourly Flex pilot. But SF CCA customers get CleanPowerSF's own generation export rate (not looked up) plus PG&E's delivery part. The model uses PG&E-bundled rates; one line on slide 10.
2. **Baseline:** our counterfactual is the household's own S3 plan, not ELRP's past-days baseline (see math item 4).
3. **ELRP after 2027:** the terms end Oct 31, 2027. Two secondary sources say a CPUC decision (D.26-10-053) keeps A.4 through 2029; not verified.
4. **Clamp vs upper bound in August:** headline the clamped value or the range?

**Decisions needed from Jhon:** (a) adopt v1.1 or keep it as a backup; (b) agree on the model program terms above; (c) who builds the R side.

## For discussion with Jhon (Ian, Dec 13)

**To settle before we build:**

1. **Time.** The talk is Tue 7 PM and the Python model has not started. v1.1 about doubles both builds: two tariff modes, S5, the clamp and upper bound, new tests, and an R rebuild. Proposal:
   - Build wholesale mode first; T7 against the existing R results needs it whatever we decide.
   - If S5 does not pass T7 by **Mon 12:00**, v1.1 becomes a backup slide.
2. **Headline.** v1.0.1 says "grouping creates value through market access". v1.1 says "a VPP program adds X on top of the export credit". Slides 2–4, 8–9 and Jhon's speaker notes follow the first. Which is the headline and which is the backup?
3. **NYC.** SF moves to retail tariffs while NYC stays at wholesale prices. Drop NYC from the main story, or show it explicitly as the wholesale-only case?
4. **Shared household data.** Demand and solar are synthetic, and under NBT their timing drives the results.
   - Both builds should read the same generated file, or T7 can fail for reasons that have nothing to do with the model.
   - E-ELEC customers are all-electric homes, so the demand profile should look like one.
5. **Who gets the $2.** ELRP A.4 pays the aggregator, and the household's share varies (Tesla passes it all through). Set β for S5, or label results "before the aggregator's share".

**Framing points:**

6. **Private vs social value.** The export credit and ELRP payments are funded by other ratepayers, so S5 measures the household's gain, part of which is a transfer. The export credit is meant to reflect forecast avoided costs; compared with 2026 realized wholesale prices it is ~1.4× midday and ~5.9× in the evening. One sentence on slide 10 heads off the cost-shift question.
7. **Stress tests.** Households on fixed retail tariffs and NBT credits never see wholesale spikes; in v1.1 the spike risk sits with the utility and ratepayers. Say this in the talk, or keep the R1/R2 stress tests as wholesale-only?
8. **Evidence for the research question.** The AI-drafted design (α, market access) missed that California VPP pay stacks on the export credit. Ian's energy knowledge caught it and primary sources confirmed it (process log L83–L88). This could go next to the six caught mistakes on slide 11.

**Limits to state:**

9. - PG&E-bundled rates, while most SF homes buy generation from CleanPowerSF.
   - Annual figures are scaled up from 5 months, with no September and no November–March.
   - The 100 × 5 kW fleet sits exactly at the 500 kW A.4 minimum.
   - The CAISO record ends Oct 9, 2026.

**Still open:**

10. - Q8 (proposed above; Ian to confirm).
    - Clamped value vs range for August.
    - Adding SF September 2026 prices: Sep 10 was a whole-grid RMO day, and four of the seven 2024 A.4 events were in September. This changes the shared data for both builds.
