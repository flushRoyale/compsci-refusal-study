"""Program A (upfront incentive) from the published Python runs: vpp/PROPOSAL_market_access.md,
with the decisions of Dec 14 (Jhon's reply): baseline = v1.0.1 (export paid alpha x wholesale),
U = $500, 10 years, plain sum as the base case and 3% / 7% discount rates as a sensitivity.

No new LP. M = market access value per household-year = value_per_household_year at beta = 0 in
value.csv (= cost(S3) - cost(S4), annualized by 8760/hours; coordination value is 0 at lambda = 0).

Conventions (our assumptions, stated in the output):
- U is paid once at the start; the aggregator earns M at the end of each year 1..10.
- Annuity factor AF(r) = (1 - (1 + r)^-10) / r, AF(0) = 10.
- Break-even upfront payment U* = M * AF(r). Household share = U / U*. Aggregator margin = U* - U (PV).
- Payback = years until the discounted sum of M reaches U: -ln(1 - r U / M) / ln(1 + r) (= U / M at r = 0);
  "never" if it does not converge, "> 10" if longer than the program.
- Risk, as Jhon proposed: the month-to-month swing of M. "Worst case" = every year looks like the
  worst month in our sample. Seasonality is predictable, so this overstates year-to-year risk.

Usage (from vpp/python): /opt/anaconda3/bin/python3 program_a.py
"""
from __future__ import annotations

import json
import math
import subprocess
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from vpp_py.data import ROOT

RUNS = {"base 10 kWh / 5 kW": ("20261213T090325Z", ""), "Powerwall 3 13.5 kWh / 11.5 kW": ("20261213T095505Z", "_pw3")}
MARKETS = ["SF", "NYC"]
MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
U = 500.0
YEARS = 10
RATES = [0.0, 0.03, 0.07]


def af(r: float) -> float:
    return float(YEARS) if r == 0 else (1 - (1 + r) ** -YEARS) / r


def payback(M: float, r: float):
    if M <= 0:
        return "never"
    if r == 0:
        n = U / M
    else:
        z = 1 - r * U / M
        if z <= 0:
            return "never"
        n = -math.log(z) / math.log(1 + r)
    return round(n, 2) if n <= YEARS else "> 10"


def load() -> pd.DataFrame:
    rows = []
    for battery, (stamp, tag) in RUNS.items():
        for m in MARKETS:
            for mo in MONTHS:
                v = pd.read_csv(ROOT / "results" / "python" / f"{stamp}_{m}_{mo}{tag}" / "value.csv")
                v = v[v.beta == 0]
                assert (v.coordination_value.abs() < 1e-6).all(), "coordination value is not 0"
                for _, r in v.iterrows():
                    rows.append({"battery": battery, "market": m, "month": mo, "alpha": r.alpha,
                                 "M": 0.0 if abs(r.value_per_household_year) < 1e-6 else r.value_per_household_year})
    return pd.DataFrame(rows)


def main():
    d = load()
    by_month = []
    for _, r in d.iterrows():
        for rate in RATES:
            us = r.M * af(rate)
            by_month.append({**r.to_dict(), "discount_rate": rate, "U_star": us,
                             "household_share_at_500": U / us if us > 0 else None,
                             "aggregator_margin_pv": us - U, "payback_years": payback(r.M, rate)})
    by_month = pd.DataFrame(by_month)

    summ = []
    for (b, m, a), g in d.groupby(["battery", "market", "alpha"], sort=False):
        M = g.M.to_numpy()
        for rate in RATES:
            A = af(rate)
            Mbar = M.mean()
            summ.append({"battery": b, "market": m, "alpha": a, "discount_rate": rate,
                         "M_mean": Mbar, "M_min": M.min(), "M_max": M.max(), "M_sd": M.std(ddof=1),
                         "month_min": g.month.iloc[M.argmin()], "month_max": g.month.iloc[M.argmax()],
                         "U_star": Mbar * A, "household_share_at_500": U / (Mbar * A) if Mbar > 0 else None,
                         "aggregator_margin_pv": Mbar * A - U, "payback_years": payback(Mbar, rate),
                         "U_star_worst_month": M.min() * A, "margin_pv_worst_month": M.min() * A - U,
                         "U_star_best_month": M.max() * A})
    summ = pd.DataFrame(summ)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "results" / "python" / f"{stamp}_program_A"
    out.mkdir(parents=True)
    by_month.to_csv(out / "program_a_by_month.csv", index=False)
    summ.to_csv(out / "program_a_summary.csv", index=False)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    (out / "run.json").write_text(json.dumps({
        "script": "vpp/python/program_a.py", "source_runs": {k: f"{s}_<market>_<month>{t}" for k, (s, t) in RUNS.items()},
        "U": U, "years": YEARS, "discount_rates": RATES, "git_commit": commit,
        "conventions": "U paid at t=0; M at the end of years 1..10; annual M = mean of 5 annualized months; "
                       "discount rates 3% and 7% are our assumptions (decided Dec 14), not sourced",
        "notes": "Python only; demand and solar synthetic (py-profiles-1); prices real 2026 day-ahead"}, indent=2) + "\n")
    pd.set_option("display.width", 200)
    base = summ[summ.battery.str.startswith("base")]
    print(base[["market", "alpha", "discount_rate", "M_mean", "M_min", "M_max", "U_star", "household_share_at_500",
                "aggregator_margin_pv", "payback_years", "U_star_worst_month", "margin_pv_worst_month"]].round(2).to_string(index=False))
    print(out)


if __name__ == "__main__":
    main()
