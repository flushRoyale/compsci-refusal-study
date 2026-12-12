# Codex review of the R implementation (Dec 11, 2026, ~20:16)

Reviewer: Codex CLI 0.173 (alpha), model `gpt-6.2-sol`, read-only sandbox, limited to `vpp/SPEC.md`, `vpp/BRIEF.md` and `vpp/R/`. The reviewer reported; Claude Code applied the fixes (see the bottom of this file). The review text below is verbatim.

A first attempt with the default model routed to an Ollama cloud service and failed (no usage credits). It produced no review.

---

1. **Disagreements with the spec**

   - **Zero capacity still allows battery activity.** `R/R/model.R:73–80, 178–185`, SPEC §§4 and 8 (T5). With `E = 0`, `P > 0`, and `e0 = 0`, the LP permits \(x=\eta_c\eta_d c\) each hour. At a negative price with \(q=p\), the battery earns money by importing the energy lost in that loop. S2 forces `P = 0`, so S3 can differ from S2. **Fix:** give zero-capacity households zero charge and discharge bounds, and test T5 with `P > 0` and a negative price.
   - **The export-price guard admits some unbounded LPs.** `R/R/model.R:30–33`, SPEC change-log Q1. The `1e-12` allowance admits \(0<q-p\le10^{-12}\). Increasing import and export by the same amount preserves every constraint and decreases the objective without bound. **Fix:** reject every \(q>p\). If prices need rounding, define that preprocessing explicitly and use the same processed prices for validation and optimization.
   - **The public `peak_floor` parameter changes the specified feasible set.** `R/R/model.R:48–49, 82, 161–162`, SPEC §§3 and 5. A negative floor lets an all-export group earn a peak credit. A positive floor can impose a charge above the specified peak. The default of zero matches §3. **Fix:** enforce \(K\ge0\) wherever the LP includes \(K\), and remove the override unless the spec adopts it.
   - **The starting-charge check is stricter than the written constraints.** `R/R/model.R:17–19`, SPEC §4. The reserve applies to \(e_t\) for \(t=1,\ldots,T\). For example, a battery starting at zero with a positive reserve can satisfy the written LP by charging to reserve in hour 1. The R parameter check rejects it first. **Fix:** let the LP enforce the hour-1 reserve, or add an explicit initial reserve constraint to the spec if the owner intends one.
   - **T6 uses a weaker tolerance for costs below one dollar.** `R/tests/testthat/test-benchmarks.R:78–79`, SPEC §8. The denominator `max(1, abs(s3$total_cost))` turns the check into an absolute tolerance in that range. For a reference cost of $0.01, it accepts a $0.000001 difference, which is a relative difference of \(10^{-4}\). **Fix:** use `abs(s3$total_cost)` for nonzero reference costs and specify a separate absolute tolerance at zero.

2. **R bugs and runtime risks**

   - **A mismatched battery list can silently change the S3 model.** `R/R/model.R:161–165, 178–185`. `solve_group()` checks `batt$n`, but S3 rebuilds each household’s battery with `n = 1`. If a two-household call receives a three-household battery list, S3 can silently ignore the third household’s parameters while S4 rejects the same inputs. **Fix:** validate `batt$n` and all battery vector lengths against `nrow(demand)` at the scenario entry point.
   - **Invalid inputs can fail late or silently change the run.** `R/R/model.R:23–33, 48–59, 123`, `R/run.R:14–28`. A negative `lambda` silently drops the peak term, `NA` fails inside `if (use_K)`, and `NA` or `-Inf` for `feeder_limit` silently disables the limit. Demand or solar containing `NA` can fail inside validation, and positive infinity can reach the solver. Zero hours can reach the `1:Tn` indexing in `solve_group()` or fail earlier in the synthetic generator. **Fix:** validate finite numeric matrices with positive dimensions, scalar finite nonnegative `lambda`, and a finite scalar feeder limit or `+Inf`. Validate CLI values before generating inputs.
   - **The starting-charge tolerance can admit contradictory solver bounds.** `R/R/model.R:17–19, 78–80`. An `e0` slightly greater than `E` can pass validation, then become a terminal lower bound greater than the upper bound. **Fix:** reject `e0 > E` before building the LP, or explicitly normalize values within a documented input tolerance.
   - **Runs started in the same second share an output directory.** `R/run.R:32–34, 46–76`. Two synthetic runs can overwrite each other’s files or leave a directory containing results from both. **Fix:** reserve a unique directory per run and stop if directory creation fails.
   - **LP indexing, signs, and matrix orientation: no issue found.** `R/R/model.R:54–151`. Variable blocks, flattened right-hand sides, and dispatch extraction all use household-major ordering. The balance, dynamics, peak, and feeder rows have the correct signs, and `A` has constraints as rows and variables as columns. I found no definite `highs::highs_solve()` argument or return-field error in the permitted files. Compatibility with the installed package version remains unverified.

3. **Test expectations**

   - **T4’s two numeric expectations are correct.** `R/tests/testthat/test-benchmarks.R:18–45`. Let \(y=e_1\). With these positive prices and \(q=p\), any same-hour charge/discharge loop adds paid energy losses. Any leftover terminal charge also adds cost. An optimum can therefore charge \(y/0.95\) in hour 1 and discharge \(0.95y\) in hour 2, for \(0\le y\le1\). Both flows fit under \(P=2\). Profit is \(y(0.95p_2-p_1/0.95)\). For \((0.02,0.05)\), the coefficient is positive, so \(y=1\), discharge is \(0.95\) kWh, and profit is **$0.0264473684**. For \((0.040,0.042)\), the coefficient is approximately \(-0.0022052632\), so \(y=0\) and optimal cost is zero. **Fix:** none for the test values.
   - **Other checked expectations: no issue found.** `R/tests/testthat/test-feasibility.R:19–53` and `test-benchmarks.R:52–92`. T1–T3 use the correct residuals and bounds, S1’s zero values follow from its inputs, and both rejection cases trigger the stated checks. T5’s closed form is correct for its fixture, which fixes `P = 0` and `lambda = 0`. T6’s expected equality follows from separability, with the tolerance issue in item 1. The coupling inequality is valid because the floored group peak is at most the sum of the floored household peaks, and S4 can use S3’s dispatch. No existing assertion was shown by reading to be incapable of passing.
   - **Acceptance coverage is partial.** `R/tests/testthat/` and `R/run.R:59–66`. The test files cover T1–T6, and the runner’s `tests.csv` records T1–T3. T7–T10 remain unverified in the permitted files. **Fix:** record T4–T6 outcomes with the run evidence and add the cross-language, forecast, CVaR, and clean-run checks when those components are available.

4. **Spec ambiguities to resolve before freezing**

   - **T4 needs a price domain and a power condition.** SPEC §8, T4. The ratio is undefined at \(p_1=0\), and the formula can fail with negative prices. For example, with \(p_1=-0.05\), \(p_2=-0.02\), and the test efficiencies, charging 2 kWh and discharging 1.805 kWh in hour 1 leaves state of charge unchanged and earns $0.00975, even though the ratio rule predicts zero. Also, \(P=2\) can bind if \(\eta_c<0.5\) for \(E=1\). **Fix:** state the benchmark for \(0\le p_1<p_2\), use the direct profit coefficient instead of the ratio, and specify \(P\ge\max(E/\eta_c,\eta_d E)\) for one-hour steps.
   - **Peak billing and the reported peak need separate definitions.** SPEC §§3, 5, and 9 and change-log Q2, `R/R/model.R:201–204`. Section 3 already sets \(K\ge0\), while Q2 calls that bound a proposal. The reported `peak_kW` is the raw maximum net import, which can be negative. **Fix:** confirm the nonnegative billed peak and specify whether `peak_kW` means that quantity or the raw signed maximum.
   - **S1/S2 peak charges and T5’s equality need a scope.** SPEC §§4–5 and 8, `R/R/model.R:166–172, 178–194`. The spec defines peak objectives for S3 and S4. R also applies the group peak charge to S1 and S2 when `lambda > 0`. With zero storage and different household peak hours, S2’s group peak charge can differ from S3’s sum of individual peak charges even when energy costs agree. **Fix:** specify baseline peak billing, define whether reported `total_cost` includes peak charges, and state whether T5 compares energy costs at `lambda = 0` or objectives under a common billing rule.
   - **The tariff, coupling, and simultaneous-dispatch rules need final wording.** SPEC §§3 and 5 and change-log Q1, `R/R/checks.R:33–36`. A fractional export tariff can violate \(q\le p\) in negative-price hours. The draft also leaves `lambda` and the feeder policy open. The statement that cycling is “never optimal” at positive prices needs a qualification: with \(p>0\) and \(q=0\), dissipating otherwise valueless surplus solar can tie an optimum. **Fix:** define the export tariff for both price signs, settle the peak charge and feeder policy, and describe simultaneous dispatch as feasible under the LP and reportable whenever it occurs.
   - **Relative comparisons need a zero-cost rule.** SPEC §8, T6–T7. A relative difference is undefined at zero, and T7 leaves the relative versus dollar tolerance undecided. **Fix:** specify the reference scale and absolute tolerance, including how the absolute and relative criteria combine.

I reviewed only the requested files and BRIEF sections. I did not run R or modify any files.

---

## What was done with each finding (Claude Code, 20:18)

| Finding | Action |
|---|---|
| Zero capacity still allows battery activity | **Real bug, confirmed.** A new test failed before the fix. Fixed: charge and discharge limits are 0 when E = 0. |
| Export-price guard tolerance | Fixed: any q > p is rejected. |
| `peak_floor` override | Removed; K >= 0 always (SPEC section 3). |
| Starting charge stricter than spec | Fixed: e0 only needs 0 <= e0 <= E; the reserve applies from hour 1. |
| T6 tolerance below $1 | Fixed: relative tolerance with an absolute floor (`within_tolerance`). |
| Mismatched battery list in S3 | Fixed: checked when the scenario starts. |
| Invalid lambda / feeder / matrix inputs | Fixed: checked early, with tests. |
| Same-second run folders | Fixed: unique run IDs; never overwrite. |
| Spec ambiguities (T4 price domain, peak billing, S1/S2 peak scope, tariff wording, zero-cost tolerance) | Logged as Q3-Q7 in the SPEC change log for Ian and the v1.0 freeze. |

Result after the fixes: 22 of 22 R tests pass.
