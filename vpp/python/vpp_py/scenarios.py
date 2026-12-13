"""Scenarios S1-S4 and S4n (SPEC v1.0.1 §2)."""
from __future__ import annotations

import numpy as np

from .model import Battery, solve_block, solve_independent

SCENARIOS = ("S1", "S2", "S3", "S4", "S4n")


def export_price_ind(p, alpha: float) -> np.ndarray:
    """q^ind_t = min(alpha * p_t, p_t) (SPEC §3)."""
    p = np.asarray(p, float)
    return np.minimum(alpha * p, p)


def run_scenario(name: str, p, d, s, battery: Battery, alpha: float = 0.0, lam: float = 0.0,
                 B_min: float = 100.0, feeder: float | None = None):
    p = np.asarray(p, float)
    d, s = np.atleast_2d(np.asarray(d, float)), np.atleast_2d(np.asarray(s, float))
    N = d.shape[0]
    no_batt = Battery(E=0.0, P=0.0, eta_c=battery.eta_c, eta_d=battery.eta_d, r=battery.r, e0=0.0)
    q_ind = export_price_ind(p, alpha)
    if name == "S1":   # no solar, no battery; nothing to export
        return solve_independent(p, q_ind, d, np.zeros_like(s), no_batt, lam, scenario=name)
    if name == "S2":   # solar, no battery
        return solve_independent(p, q_ind, d, s, no_batt, lam, scenario=name)
    if name == "S3":   # solar + battery, each household on its own
        return solve_independent(p, q_ind, d, s, battery, lam, scenario=name)
    if name == "S4":   # VPP, wholesale export price
        if N * battery.P < B_min:
            raise ValueError(f"S4 not defined: sum of battery power {N * battery.P} kW < B_min {B_min} kW (SPEC 4.9)")
        return solve_block(p, p.copy(), d, s, battery, lam=lam, group_peak=True, feeder=feeder, scenario=name)
    if name == "S4n":  # VPP coordination at the individual export price
        return solve_block(p, q_ind, d, s, battery, lam=lam, group_peak=True, feeder=feeder, scenario=name)
    raise ValueError(f"unknown scenario {name}")
