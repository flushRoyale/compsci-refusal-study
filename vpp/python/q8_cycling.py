"""Q8 option B: how much of each scenario's cost and of the VPP value comes from simultaneous
charge/discharge at negative prices? Re-solves the same runs (same model, profiles, seed) to get the
full hourly dispatch, checks the totals match the published summary.csv, then reports two measures.

1. neg_hour_share: share of energy cost (in $) that falls in hours with p < 0 (crude upper bound).
2. cycling_bound: for each household-hour with c > 0 and x > 0, replace (c, x) by the one-way dispatch with
   the same state-of-charge change. That plan uses L less grid energy:
       L = x (1/(eta_c eta_d) - 1)  if eta_c c - x/eta_d >= 0,   else   L = c (1 - eta_c eta_d).
   Its extra cost is -p_t * L (> 0 when p_t < 0). The netted plan is feasible without cycling when the
   household's net import stays >= L (checked), so LP cost <= one-mode optimum <= LP cost + bound:
   the bound is an UPPER bound on what an exact one-mode constraint (option C) would add.
   Caveat: in about 6% of cycling household-hours (SF Apr/Jun 2026) the netted plan would need to export
   at q <= 0 with no solar left to curtail, so it is not feasible as constructed; there the bound is an
   approximation (counted in netting_infeasible_household_hours).

Usage (from vpp/python): /opt/anaconda3/bin/python3 q8_cycling.py --stamp 20261213T090325Z
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from vpp_py.data import ROOT, load_prices, make_profiles
from vpp_py.model import Battery
from vpp_py.scenarios import run_scenario

MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
CASES = [("S1", None), ("S2", 0.0), ("S3", 0.0), ("S4n", 0.0), ("S4", None),
         ("S2", 0.5), ("S3", 0.5), ("S4n", 0.5), ("S2", 1.0), ("S3", 1.0), ("S4n", 1.0)]
TOL = 1e-6


def cycling_bound(sol):
    b = sol.battery
    cyc = (sol.c > TOL) & (sol.x > TOL)
    delta = b.eta_c * sol.c - sol.x / b.eta_d
    L = np.where(delta >= 0, sol.x * (1 / (b.eta_c * b.eta_d) - 1), sol.c * (1 - b.eta_c * b.eta_d))
    L = np.where(cyc, L, 0.0)
    P = np.broadcast_to(sol.p, sol.gp.shape)
    Q = np.broadcast_to(sol.q, sol.gp.shape)
    old = P * sol.gp - Q * sol.gm
    net_new = (sol.gp - sol.gm) - L                       # netted plan needs L less from the grid
    # Freed energy: import less; if net turns negative, export it when q > 0, else curtail more solar.
    new = np.where(net_new >= 0, P * net_new, np.where(Q > 0, Q * net_new, 0.0))
    spare_curtail = sol.s - sol.u
    infeasible = cyc & (net_new < -TOL) & (Q <= 0) & (-net_new > spare_curtail + TOL)
    extra = np.where(cyc, new - old, 0.0)                 # cost of the netted (no-cycling) plan minus LP
    return float(extra.sum()), float(extra[:, sol.p >= 0].sum()), int(cyc.sum()), int(infeasible.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stamp", required=True)
    args = ap.parse_args()
    res_dir = ROOT / "results" / "python"
    rows, values = [], []
    for market in ("SF", "NYC"):
        for month in MONTHS:
            pr = load_prices(market, month)
            p = pr["p"].to_numpy()
            n_neg = int((p < 0).sum())
            d, s, _ = make_profiles(market, pr["timestamp"], N=100)
            pub = pd.read_csv(res_dir / f"{args.stamp}_{market}_{month}" / "summary.csv")
            cost = {}
            for name, a in CASES:
                if n_neg == 0 and name not in ("S3", "S4"):   # no negative prices: nothing to measure
                    continue
                sol = run_scenario(name, p, d, s, Battery(), alpha=0.0 if a is None else a, lam=0.0, B_min=100.0)
                ref = pub[(pub.scenario == name) & ((pub.alpha.isna()) if a is None else (pub.alpha == a))].total_cost.iloc[0]
                hourly = (sol.gp * p[None, :] - sol.gm * sol.q[None, :]).sum(axis=0)
                bound, bound_pos, cyc_hh, infeas = cycling_bound(sol)
                rows.append({
                    "market": market, "month": month, "scenario": name, "alpha": "" if a is None else a,
                    "negative_price_hours": n_neg, "total_cost": sol.total_cost,
                    "matches_published": abs(sol.total_cost - ref) <= max(1e-6, 1e-9 * abs(ref)),
                    "cost_in_negative_hours": float(hourly[p < 0].sum()),
                    "cycling_household_hours": cyc_hh, "cycling_bound_usd": bound,
                    "cycling_bound_in_nonneg_hours_usd": bound_pos, "netting_infeasible_household_hours": infeas,
                })
                cost[(name, a)] = (sol.total_cost, bound)
            for a in (0.0, 0.5, 1.0):
                if ("S3", a) in cost and ("S4", None) in cost:
                    (c3, b3), (c4, b4) = cost[("S3", a)], cost[("S4", None)]
                    v = c3 - c4
                    values.append({"market": market, "month": month, "alpha": a, "total_value_S3_minus_S4": v,
                                   "S3_bound": b3, "S4_bound": b4,
                                   "value_low": v - b4, "value_high": v + b3,
                                   "max_shift_share_of_value": (max(b3, b4) / abs(v)) if v else None})
    out = res_dir / f"{args.stamp}_q8_cycling"
    out.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(out / "cycling_by_scenario.csv", index=False)
    pd.DataFrame(values).to_csv(out / "value_bounds.csv", index=False)
    (out / "run.json").write_text(json.dumps({"source_runs": f"{args.stamp}_<market>_<month>", "script": "vpp/python/q8_cycling.py",
                                              "measure": __doc__}, indent=1))
    print(out)


if __name__ == "__main__":
    main()
