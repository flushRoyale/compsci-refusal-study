# VPP assumptions for Jhon and Ian to review

December 12, 2026. T5 is settled in the frozen v1.0.1 specification. The recommendations on battery operation and the bid threshold are for Jhon and Ian to confirm before presenting results. The Python implementation should use the frozen specification.

## T5 already corrected in v1.0.1

At λ = 0, S2 can curtail all solar and import all demand when the import price is negative. The hourly cost is then p × demand. For nonnegative import prices, use the residual-demand and surplus-export formula in T5. S3 with zero battery capacity still has the same total cost as S2 under identical tariff settings. This corrects the benchmark and leaves the optimization unchanged. [Specification §8](SPEC.md#8-acceptance-tests-both-implementations)

## Decision 1. Keep the LP and test the effect of simultaneous cycling

Keep the frozen LP as the baseline. At negative wholesale import prices, the model can earn revenue by consuming electricity through battery losses. Add a sensitivity that prohibits charging and discharging in the same hour. Hold the prices, export rules, and other settings fixed so the sensitivity measures the effect of this constraint. Start with SF April. Published computational experiments identify simultaneous charging and discharging as a recurring artifact of continuous battery relaxations under negative prices. [Linear and Second-order-cone Valid Inequalities for Problems with Storage](https://arxiv.org/abs/2506.21470) Compare S3, S4n, S4, and the resulting S3–S4 value under both formulations. Report the number of distinct fleet clock hours with cycling and the total affected household-hours as separate measures.

Suggested slide wording: “The baseline permits simultaneous charging and discharging. At negative prices, battery losses can earn modeled import revenue. We report how modeled value changes when each battery can operate in only one mode per hour.” Use the last sentence after the sensitivity is complete. [Specification §5.3](SPEC.md#53-simultaneous-charge-and-discharge)

## Decision 2. Treat the minimum bid as a model assumption

CAISO tariff §4.17.5.1 sets a 100 kW minimum size for a distributed energy resource aggregation. NYISO Manual 38 §2.2.2 instead specifies a 100 kW minimum offer per response type, and NYISO describes a 10 kW minimum capability for individual resources in its DER participation model. The modeled 5 kW batteries alone do not demonstrate individual eligibility in NYISO. The 100 kW CAISO size rule alone does not establish resource adequacy qualification. [CAISO tariff §4.17.5.1](https://www.caiso.com/documents/conformed-tariff-as-of-feb-27-2026.pdf#page=95) · [NYISO Aggregation Manual §2.2.2](https://www.nyiso.com/documents/20142/2923301/M-38-Aggregation-Final-v1-0.pdf#page=16) · [NYISO DER fact sheet](https://www.nyiso.com/documents/20142/23494579/2024-DER-Fact-Sheet.pdf/914f93cc-8d62-6ad6-0329-1e39c22fa7db#page=1)

Keep the fleet capacity screen and count hours with positive fleet net exports below 100 kW. The baseline still credits those exports at the modeled export price. Describe the result as a stylized market-access scenario. NYISO's minimum applies to offers, so an hourly net-export count alone cannot establish whether an offer would comply.

Suggested slide wording: “The fleet must have enough installed battery power to meet the modeled threshold. Hourly exports below that threshold are still credited in the simulation and counted separately.” [Specification §4–§5](SPEC.md#4-constraints)

## Before using a headline dollar figure

Run the specified individual-export sensitivities at α = 0.5 and α = 1 alongside α = 0. Show how the assumed export credit changes the estimated value of market access. Report modeled wholesale value for synthetic households in monthly fleet dollars. Keep household compensation separate. [Specification §3 and §5](SPEC.md#3-notation)

California's Net Billing Tariff bases retail export credits on the CPUC Avoided Cost Calculator. The α values are wholesale-price sensitivity settings. A California retail-bill estimate would require the applicable import tariff and hour-specific export credits. [CPUC Net Energy Metering and Net Billing](https://www.cpuc.ca.gov/nem)
