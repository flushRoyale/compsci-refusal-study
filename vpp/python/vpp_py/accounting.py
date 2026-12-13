"""Value created vs value shared (SPEC v1.0.1 §5.4), and summary metrics (§5.1, §9)."""
from __future__ import annotations

import numpy as np

TOL = 1e-6


def value_row(cost_s3, cost_s4n, cost_s4, N, hours, alpha, beta, signup):
    coord = cost_s3 - cost_s4n
    access = cost_s4n - cost_s4
    total = cost_s3 - cost_s4
    v = total / N * 8760.0 / hours
    margin = (1 - beta) * v
    return {
        "N": N, "hours": hours, "alpha": alpha, "beta": beta, "signup": signup,
        "coordination_value": coord, "market_access_value": access, "total_value": total,
        "value_per_household_year": v, "household_payment_year": beta * v, "aggregator_margin_year": margin,
        "signup_payback_years": (signup / margin) if margin > 0 else "never",
    }


def summary_row(sol, B_min=None, strategy="baseline", stress="none"):
    net_group = sol.net.sum(axis=0)
    cycling = (sol.c > TOL) & (sol.x > TOL)
    row = {
        "scenario": sol.scenario, "strategy": strategy, "stress": stress,
        "total_cost": sol.total_cost, "energy_cost": sol.energy_cost, "peak_cost": sol.peak_cost,
        "peak_kW": float(net_group.max()),
        "export_kWh": float(sol.gm.sum()), "curtailed_kWh": float(sol.u.sum()),
        "simultaneous_hours": int(cycling.any(axis=0).sum()),
        "below_min_bid_hours": "",
        "cvar95": "", "worst_case": "",
    }
    if B_min is not None and sol.scenario in ("S4", "S4n"):
        net_export = -net_group
        row["below_min_bid_hours"] = int(((net_export > TOL) & (net_export < B_min - TOL)).sum())
    row["_simultaneous_household_hours"] = int(cycling.sum())
    return row
