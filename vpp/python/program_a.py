"""Program A (upfront incentive) from the published Python runs: vpp/PROPOSAL_market_access.md,
with the decisions of Dec 14 (Jhon's reply): baseline = v1.0.1 (export paid alpha x wholesale),
U = $500, 10 years, plain sum as the base case and 3% / 7% discount rates as a sensitivity.
These are the project's Program A numbers (decided Dec 14); the R-side analysis
(vpp/analysis/program_a/) is the independent check, compared by program_a_compare.py.

No new LP. M = market access value per household-year = value_per_household_year at beta = 0 in
value.csv (= cost(S3) - cost(S4), annualized by 8760/hours; coordination value is 0 at lambda = 0).
Values below ZERO_TOL (float residue at alpha = 1) count as 0.

Shared conventions (both sides): U paid once at the start; M received at the end of each year
1..10; M = equal-weight mean of the five annualized months; U* = M * AF(r), AF(r) = (1-(1+r)^-10)/r,
AF(0) = 10; household share = U / U*; aggregator margin = U* - U (present value).

Primary measures (Ian):
- payback_discounted_years: fractional years until the discounted sum of M reaches U,
  -ln(1 - r U / M) / ln(1 + r) (= U / M at r = 0); "> 10" past the program, "never" if M = 0 or no
  convergence.
- M_sd_sample: month-to-month standard deviation with n - 1.
- Worst case at every discount rate: margin if every year looked like the worst month.

R-compatible measures (same definitions as vpp/analysis/program_a/REPORT.md), for comparability:
- payback_simple_years = U / M, not capped at 10 ("never" if M = 0).
- payback_discounted_whole_years = first year-end t in 1..10 with cumulative discounted M >= U;
  0 when U = 0 and M > 0; "not within 10 years"; "never" if M = 0.
- M_sd_population (n) and cv_population = M_sd_population / M.
- worst_month_world_undiscounted = 10 * min month, and whether it covers $500.
- program_a_grid.csv: the R side's long format for U in {0, 250, ..., 3000}.

Risk caveat: seasons are predictable and the sample is one year, so the month swing overstates
year-to-year risk.

Usage (from vpp/python): /opt/anaconda3/bin/python3 program_a.py
"""
from __future__ import annotations

import json
import math
import subprocess
from datetime import datetime, timezone

import pandas as pd

from vpp_py.data import ROOT

RUNS = {"base 10 kWh / 5 kW": ("20261213T090325Z", "", "program_a_grid.csv"),
        "Powerwall 3 13.5 kWh / 11.5 kW": ("20261213T095505Z", "_pw3", "program_a_grid_pw3.csv")}
MARKETS = ["SF", "NYC"]
MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
U = 500.0
UPFRONTS = [0, 250, 500, 750, 1000, 1500, 2000, 3000]
YEARS = 10
RATES = [0.0, 0.03, 0.07]
ZERO_TOL = 1e-6


def af(r: float) -> float:
    return float(YEARS) if r == 0 else (1 - (1 + r) ** -YEARS) / r


def payback_fractional(M: float, r: float, u: float = U):
    """Primary: fractional years to recover u from discounted receipts."""
    if M <= 0:
        return "never"
    if r == 0:
        n = u / M
    else:
        z = 1 - r * u / M
        if z <= 0:
            return "never"
        n = -math.log(z) / math.log(1 + r)
    return round(n, 2) if n <= YEARS else "> 10"


def payback_simple(M: float, u: float = U):
    """R-compatible: U / M, uncapped."""
    return u / M if M > 0 else "never"


def payback_whole_years(M: float, r: float, u: float = U):
    """R-compatible: first year-end with cumulative discounted receipts >= u."""
    if M <= 0:
        return "never"
    if u <= 0:
        return 0
    cum = 0.0
    for t in range(1, YEARS + 1):
        cum += M / (1 + r) ** t
        if cum >= u - 1e-9:
            return t
    return "not within 10 years"


def load() -> pd.DataFrame:
    rows = []
    for battery, (stamp, tag, _) in RUNS.items():
        for m in MARKETS:
            for mo in MONTHS:
                v = pd.read_csv(ROOT / "results" / "python" / f"{stamp}_{m}_{mo}{tag}" / "value.csv")
                v = v[v.beta == 0]
                assert (v.coordination_value.abs() < 1e-6).all(), "coordination value is not 0"
                for _, r in v.iterrows():
                    M = r.value_per_household_year
                    rows.append({"battery": battery, "market": m, "month": mo, "alpha": r.alpha,
                                 "M": 0.0 if abs(M) < ZERO_TOL else M})
    return pd.DataFrame(rows)


def main():
    d = load()
    by_month = []
    for _, r in d.iterrows():
        for rate in RATES:
            us = r.M * af(rate)
            by_month.append({**r.to_dict(), "discount_rate": rate, "U_star": us,
                             "household_share_at_500": U / us if us > 0 else None,
                             "aggregator_margin_pv": us - U,
                             "payback_discounted_years": payback_fractional(r.M, rate)})
    by_month = pd.DataFrame(by_month)

    summ, grids = [], {}
    for (b, m, a), g in d.groupby(["battery", "market", "alpha"], sort=False):
        M = g.M.to_numpy()
        Mbar = float(M.mean())
        sd_pop = float(M.std(ddof=0))
        for rate in RATES:
            A = af(rate)
            summ.append({
                "battery": b, "market": m, "alpha": a, "discount_rate": rate,
                "M_mean": Mbar, "M_min": M.min(), "M_max": M.max(),
                "month_min": g.month.iloc[M.argmin()], "month_max": g.month.iloc[M.argmax()],
                "U_star": Mbar * A, "household_share_at_500": U / (Mbar * A) if Mbar > 0 else None,
                "aggregator_margin_pv": Mbar * A - U,
                # primary (Ian)
                "payback_discounted_years": payback_fractional(Mbar, rate),
                "M_sd_sample": float(M.std(ddof=1)),
                "U_star_worst_month": M.min() * A, "margin_pv_worst_month": M.min() * A - U,
                "U_star_best_month": M.max() * A,
                # R-compatible
                "payback_simple_years": payback_simple(Mbar),
                "payback_discounted_whole_years": payback_whole_years(Mbar, rate),
                "M_sd_population": sd_pop, "cv_population": sd_pop / Mbar if Mbar > 0 else None,
                "worst_month_world_undiscounted": YEARS * M.min(),
                "worst_month_covers_500_undiscounted": bool(YEARS * M.min() >= U),
                "best_month_world_undiscounted": YEARS * M.max()})
            for u in UPFRONTS:
                us = Mbar * A
                grids.setdefault(b, []).append({
                    "market": m.lower(), "alpha": a, "discount_rate": rate, "upfront_usd": u,
                    "annual_value_usd": Mbar, "break_even_upfront_usd": us,
                    "household_share": u / us if us > 0 else None, "aggregator_margin_usd": us - u,
                    "payback_years": payback_simple(Mbar, u),
                    "discounted_payback_years": payback_whole_years(Mbar, rate, u)})
    summ = pd.DataFrame(summ)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "results" / "python" / f"{stamp}_program_A"
    out.mkdir(parents=True)
    by_month.to_csv(out / "program_a_by_month.csv", index=False)
    summ.to_csv(out / "program_a_summary.csv", index=False)
    for b, (_, _, fname) in RUNS.items():
        pd.DataFrame(grids[b]).to_csv(out / fname, index=False)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (out / "run.json").write_text(json.dumps({
        "script": "vpp/python/program_a.py",
        "source_runs": {k: f"{s}_<market>_<month>{t}" for k, (s, t, _) in RUNS.items()},
        "U": U, "upfront_grid": UPFRONTS, "years": YEARS, "discount_rates": RATES, "zero_tol": ZERO_TOL,
        "git_commit": commit,
        "conventions": "U paid at t=0; M at the end of years 1..10; annual M = mean of 5 annualized months; "
                       "discount rates 3% and 7% are our assumptions (decided Dec 14), not sourced. "
                       "Primary: fractional discounted payback, sample SD, discounted worst case. "
                       "R-compatible columns and program_a_grid*.csv follow vpp/analysis/program_a/REPORT.md",
        "supersedes": "20261214T224736Z_program_A (same numbers; added R-compatible measures and the U grid)",
        "notes": "Python only; demand and solar synthetic (py-profiles-1); prices real 2026 day-ahead"}, indent=2) + "\n")
    print(out)


if __name__ == "__main__":
    main()
