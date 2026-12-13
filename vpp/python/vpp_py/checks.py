"""Run-time acceptance checks on a solution (SPEC §8: T1, T2, T3, T11). Each returns (passed, detail)."""
from __future__ import annotations

import numpy as np

TOL = 1e-6


def check_T1(sol):
    resid = sol.d + sol.c - sol.x - (sol.s - sol.u) - (sol.gp - sol.gm)
    m = float(np.abs(resid).max())
    return m <= TOL, f"max |energy balance residual| = {m:.3e} kWh"


def check_T2(sol):
    b = sol.battery
    viol = max(
        float((b.r * b.E - sol.e).max()), float((sol.e - b.E).max()),
        float((sol.c - b.P).max()), float((sol.x - b.P).max()),
        float((-sol.c).max()), float((-sol.x).max()),
        float((-sol.u).max()), float((sol.u - sol.s).max()),
        0.0,
    )
    # battery dynamics (part of the battery limits)
    e_prev = np.hstack([np.full((sol.e.shape[0], 1), b.start), sol.e[:, :-1]])
    dyn = float(np.abs(sol.e - e_prev - b.eta_c * sol.c + sol.x / b.eta_d).max()) if b.E > 0 else 0.0
    return max(viol, dyn) <= TOL, f"max bound violation = {viol:.3e}; max dynamics residual = {dyn:.3e}"


def check_T3(sol):
    b = sol.battery
    short = float((b.start - sol.e[:, -1]).max())
    return short <= TOL, f"max (e_0 - e_T) = {short:.3e} kWh"


def check_T11(sol):
    mask = sol.q <= 0
    m = float(sol.gm[:, mask].max()) if mask.any() else 0.0
    return m <= 1e-9, f"max export in {int(mask.sum())} hours with q <= 0: {m:.3e} kWh"
