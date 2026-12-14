# Final paper delivery

- [index.html](index.html) is the self-contained HTML draft for Jhon and Ian. The copy follows the Dec 14 shared-profile runs and the revised speaker notes.
- [numbers.py](numbers.py) reads the archived results, without invoking either model, and generates [numbers.csv](numbers.csv). Run `/opt/anaconda3/bin/python3 final-paper/numbers.py` from the repository root.
- The paper keeps the formal T7 total-cost result pending. The comparison in the ledger covers annualized value only. The reserve exercise uses the shared-profile R runs.

## Number audit

The HTML check passed for all 21 CSV-backed displays. It verified rounding or the stated bound, inventoried the remaining numeric tokens, checked the local links and checked every ledger source path. The paper has 2,894 visible words by whitespace count, including headings and tables. The abstract has 134 words.

| Paper display | Row in numbers.csv |
| --- | --- |
| SF $125, $81, $0 | `r_sf_a0_mean`, `r_sf_a0.5_mean`, `r_sf_a1_mean` |
| NYC $306, $200, $0 | `r_nyc_a0_mean`, `r_nyc_a0.5_mean`, `r_nyc_a1_mean` |
| Python headline values to the dollar | Corresponding `python_*_mean` rows |
| Below $0.000002 per household per year | `max_monthly_gap` |
| Coordination zero to cents | `max_coordination` |
| $500 sign-up, 4.0 years SF, 1.6 years NYC | `signup`, `r_sf_a0_payback`, `r_nyc_a0_payback` |
| 20%, 40% reserves | `risk_R1_reserve`, `risk_R2_reserve` |
| SF mean costs $9.49, $13.17 | `risk_sf_R1_mean`, `risk_sf_R2_mean` |
| SF worst costs $47.33, $46.25 | `risk_sf_R1_worst`, `risk_sf_R2_worst` |
| NYC mean net revenue $93.86, $80.89 | `risk_nyc_R1_mean`, `risk_nyc_R2_mean` |
| NYC worst net revenue $30.88, $26.80 | `risk_nyc_R1_worst`, `risk_nyc_R2_worst` |
| About 3% cycling estimate | `cycling_max` |

The ledger also has each monthly input to the means under `{r,python}_{sf,nyc}_a{0,0.5,1}_{04,06,07,08,10}`, the Python paybacks under `python_{sf,nyc}_a0_payback` and the largest difference of the means under `max_mean_gap`. All paths are relative to the repository root.

| Other numbers and numbered identifiers in the paper | Named source |
| --- | --- |
| ECON 630-02, Dec 14, 2026 | [README](../README.md) and [paper brief](../report/decisions/2026-12-14_final_paper_brief.md) |
| Part 1 and Part 2, pilot n = 1 per model | [Process report](../report/index.html), Part 1 and project overview |
| Becker (1968) | [Process report](../report/index.html), Sources |
| Dec 11 pivot, 29 minutes | [Process report](../report/index.html), pivot section; [process log](../report/process_log.csv), L16 and L23, 18:43 to 19:12 |
| April, June, July, August and October 2026; five sample months; 100 households; 10 kWh; 5 kW | [SPEC](../vpp/SPEC.md), design inputs and data; corresponding result manifests in the ledger |
| Shared profile identifier `py-profiles-1` | [Process log](../report/process_log.csv), L95–L96; corresponding result manifests |
| S1, S2, S3, S4, S4n; α = 0, 0.5 and 1; β = 0; spec v1.0.1 | [SPEC](../vpp/SPEC.md), scenarios, value accounting and change log; archived value files for the run settings |
| 100 kW modeled threshold, 10 kW NYISO per-device minimum | [SPEC](../vpp/SPEC.md), precondition; [source checks](../vpp/SOURCES_CHECK.md), CAISO and NYISO entries |
| T1–T12 labels and formal T7 pending; Dec 14 Python rerun | [SPEC](../vpp/SPEC.md), acceptance tests; [validation record](../vpp/VALIDATION.md), test status and T10 |
| Dec 12 parallel build | [Build decision](../report/decisions/2026-12-12_real_prices_build.md) |
| R1, R2 and multiplier 1; seven-day forecast stated as a week | [Reserve protocol](../vpp/RISK_RUN_PLAN.md) and [SF](../vpp/results/R/risk_py-profiles-1_sf_2026-04/summary.csv) / [NYC](../vpp/results/R/risk_py-profiles-1_nyc_2026-07/summary.csv) reserve summaries |
| v1.1, D23, D25 | [Process report](../report/index.html), decision log; [California proposal](../vpp/PROPOSAL_v1.1.md) |

## Checks, findings and corrections

- Before drafting prose, copied the five SF α = 0 monthly values from the R exports and checked the arithmetic to cents. `(78.73 + 95.30 + 155.84 + 201.91 + 95.31) / 5 = 125.418`. Using the unrounded exports gives 125.42059637532903, which also rounds to $125.42. Every α = 1 monthly value and mean rounds to $0.00 in both languages. A few NYC cells carry floating-point residuals, at most about 5.53e-14 USD per household per year.
- Largest R−Python absolute difference is approximately 1.32315e-6 USD per household per year across monthly values and 5.65013e-7 across the five-month means. These are diagnostics for value and do not substitute for T7.
- The archived cycling maximum is 3.043686%, so the paper says “about 3%.” The older wording “at most 3%” is only valid as a rounded description. NYC worst-day net revenue falls with the higher reserve.
- The first numbers-script run failed because the requested filename `numbers.py` shadowed Python's standard-library `numbers` module, which `decimal` imports. I switched to `math.fsum` for the means and kept raw float residuals. The first arithmetic check also assumed exact zeros and used a one-cent transcription error in the manual July fixture. The corrected check separately tests near-zero residuals and rounding to cents.
- Responsive CSS uses a bounded reading column, viewport-aware padding and fixed-width tables with wrapping cells. Browser verification remains unconfirmed because the browser access host was unavailable and the local headless Chrome invocation returned no render.

## Questions for Jhon

- After Ian runs T7, which comparison artifact should replace the pending marker in the paper?
- Should a later revision retain the single-number cycling summary or show the market-month bounds and approximate cases in a short appendix?
- Should the California follow-up quantify the relevant bundled and community-choice tariffs separately before the next public version?
