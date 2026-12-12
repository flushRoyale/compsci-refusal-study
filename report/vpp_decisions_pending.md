# VPP decisions for Jhon and Ian

**Resolved on December 12, 2026:** Jhon and Ian settled these choices, and `vpp/SPEC.md` is frozen as v1.0 (see its change log). Kept: all five months with the highlights below, a check at λ = 0, and q = p for the VPP. Changed after Ian's input: market access through the minimum bid is the main coupling mechanism (the peak charge is secondary, with λ = 0 in headline runs); exports stop when they are not paid (economic curtailment); and households' pay is a separate rule. The table below is Codex's original recommendation, kept for the record.

December 11, 2026. San Francisco is the primary study area and NYC is the comparison, as directed by Jhon. The modeling choices below are recommendations for Jhon and Ian to approve before the specification is frozen.

| Decision | Recommendation | What Jhon and Ian need to settle |
| --- | --- | --- |
| Study periods | Use all five matched local months (April, June, July, August and October 2026) for the baseline. Highlight April for SF negative prices, October for SF spikes and July for NYC spikes. Show both markets in each highlighted month. | Confirm the baseline and highlighted periods. |
| Coordination value | Start with the aggregate peak charge as the sole shared mechanism. Verify zero coordination gains with λ = 0. For positive λ, score both independent and coordinated dispatch under the same realized group objective and report energy cost and peak separately. | Agree on the λ values and their units and billing horizon. |
| Export and negative prices | Preserve observed wholesale prices. Start with q = p as a benchmark. Enforce q ≤ p with the current LP, and check for simultaneous charging and discharging. If it occurs, test sensitivity to an explicit one-mode-per-hour constraint. | Choose the export rule and decide whether to impose one operating mode in the flagship model. |
| Forecast risk | After the baseline checks pass, compare the prior-week forecast strategy with a higher-reserve strategy on common realized hours. Add CVaR after validating scenario construction and the tail calculation. | Agree on the reserve level, the forecast evaluation window and the CVaR scenarios. |

[Hourly data and comparison](../vpp/data/CANDIDATES.md) · [Shared specification](../vpp/SPEC.md)
