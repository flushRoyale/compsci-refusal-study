"""Linear program of SPEC v1.0.1 §3–§5 for a block of households solved together.

Variables per household i and hour t (all >= 0): charge c, discharge x, state of charge e,
grid import gp (g+), grid export gm (g-), curtailed solar u. Optional peak variable(s) K.
Solved with scipy.optimize.linprog (HiGHS).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import scipy
import scipy.sparse as sp
from scipy.optimize import linprog

N_VARS = 6  # c, x, e, gp, gm, u
C, X, E_, GP, GM, U = range(N_VARS)
Q_RULE_TOL = 1e-12


@dataclass
class Battery:
    E: float = 10.0          # kWh
    P: float = 5.0           # kW (dt = 1 h, so also kWh per hour)
    eta_c: float = 0.95
    eta_d: float = 0.95
    r: float = 0.20          # minimum reserve share of E
    e0: float | None = None  # starting state of charge, default 0.5 * E

    @property
    def start(self) -> float:
        return 0.5 * self.E if self.e0 is None else self.e0


@dataclass
class Solution:
    scenario: str
    p: np.ndarray            # (T,) import price
    q: np.ndarray            # (T,) export price used
    d: np.ndarray            # (N, T)
    s: np.ndarray            # (N, T)
    battery: Battery
    lam: float
    group_peak: bool
    c: np.ndarray
    x: np.ndarray
    e: np.ndarray
    gp: np.ndarray
    gm: np.ndarray
    u: np.ndarray
    K: np.ndarray            # billed peak(s): (1,) for the group, (N,) for individual
    status: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def energy_cost(self) -> float:
        return float((self.gp @ self.p).sum() - (self.gm @ self.q).sum())

    @property
    def net(self) -> np.ndarray:
        return self.gp - self.gm

    @property
    def billed_peaks(self) -> np.ndarray:
        """Billed peak: K >= 0 and K >= net import (group sum or own), recomputed from the dispatch."""
        if self.group_peak:
            return np.array([max(0.0, float(self.net.sum(axis=0).max()))])
        return np.maximum(0.0, self.net.max(axis=1))

    @property
    def peak_cost(self) -> float:
        return float(self.lam * self.billed_peaks.sum())

    @property
    def total_cost(self) -> float:
        return self.energy_cost + self.peak_cost


def _check_inputs(p, q, d, s, battery):
    p, q = np.asarray(p, float), np.asarray(q, float)
    d, s = np.atleast_2d(np.asarray(d, float)), np.atleast_2d(np.asarray(s, float))
    T = p.shape[0]
    if q.shape != (T,) or d.shape[1] != T or s.shape != d.shape:
        raise ValueError("shape mismatch between prices and profiles")
    if np.any(q > p + Q_RULE_TOL):
        bad = int(np.argmax(q > p + Q_RULE_TOL))
        raise ValueError(f"input rule SPEC 4.8 broken: q_t > p_t at t={bad} (q={q[bad]}, p={p[bad]})")
    if np.any(d < 0) or np.any(s < 0):
        raise ValueError("demand and solar must be non-negative")
    if battery.E < 0 or battery.P < 0 or not (0 <= battery.start <= battery.E):
        raise ValueError("battery parameters out of range")
    return p, q, d, s


def solve_block(p, q, d, s, battery: Battery, lam: float = 0.0, group_peak: bool = True,
                feeder: float | None = None, scenario: str = "") -> Solution:
    """Solve the N households in d/s as ONE linear program (SPEC §5).

    group_peak=True: one peak K >= sum_i net_i,t (S4, S4n). group_peak=False: one K_i per household
    (used for a single household when solving S1-S3 separately). K is only added when lam > 0;
    with lam = 0 it does not affect the objective and the billed peak is recomputed from the dispatch.
    """
    p, q, d, s = _check_inputs(p, q, d, s, battery)
    N, T = d.shape
    nb = N_VARS * T
    n_peak = (1 if group_peak else N) if lam > 0 else 0
    n = N * nb + n_peak

    def idx(i, var):
        return i * nb + var * T + np.arange(T)

    # Objective
    cost = np.zeros(n)
    for i in range(N):
        cost[idx(i, GP)] = p
        cost[idx(i, GM)] = -q
    if n_peak:
        cost[N * nb:] = lam

    # Bounds
    lb = np.zeros(n)
    ub = np.full(n, np.inf)
    no_battery = battery.E <= 0
    r_e = battery.r * battery.E
    for i in range(N):
        ub[idx(i, C)] = 0.0 if no_battery else battery.P
        ub[idx(i, X)] = 0.0 if no_battery else battery.P
        lb[idx(i, E_)] = r_e
        ub[idx(i, E_)] = battery.E
        lb[idx(i, E_)[-1]] = max(r_e, battery.start)       # end of horizon e_T >= e_0
        ub[idx(i, GM)] = np.where(q <= 0, 0.0, np.inf)      # economic curtailment (SPEC 4.7)
        ub[idx(i, U)] = s[i]
    if lb[: N * nb].max() > 0 and np.any(lb > ub):
        raise ValueError("infeasible bounds (check reserve, capacity and start)")

    # Equality constraints: balance and battery dynamics, 2*N*T rows
    rows, cols, vals = [], [], []
    b_eq = np.zeros(2 * N * T)
    t = np.arange(T)
    for i in range(N):
        r0 = 2 * i * T
        # balance: c - x + u - gp + gm = s - d
        for var, coef in ((C, 1.0), (X, -1.0), (U, 1.0), (GP, -1.0), (GM, 1.0)):
            rows.append(r0 + t); cols.append(idx(i, var)); vals.append(np.full(T, coef))
        b_eq[r0:r0 + T] = s[i] - d[i]
        # dynamics: e_t - e_{t-1} - eta_c c_t + x_t / eta_d = 0 (t=0: = e0)
        r1 = r0 + T
        rows.append(r1 + t); cols.append(idx(i, E_)); vals.append(np.ones(T))
        rows.append(r1 + t[1:]); cols.append(idx(i, E_)[:-1]); vals.append(-np.ones(T - 1))
        if not no_battery:
            rows.append(r1 + t); cols.append(idx(i, C)); vals.append(np.full(T, -battery.eta_c))
            rows.append(r1 + t); cols.append(idx(i, X)); vals.append(np.full(T, 1.0 / battery.eta_d))
        b_eq[r1] = battery.start
    A_eq = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                         shape=(2 * N * T, n))

    # Inequalities: peak and optional feeder limit
    ub_rows, ub_cols, ub_vals, b_ub = [], [], [], []
    row = 0
    if n_peak:
        if group_peak:   # sum_i (gp - gm) - K <= 0
            for i in range(N):
                ub_rows += [row + t, row + t]; ub_cols += [idx(i, GP), idx(i, GM)]
                ub_vals += [np.ones(T), -np.ones(T)]
            ub_rows.append(row + t); ub_cols.append(np.full(T, N * nb)); ub_vals.append(-np.ones(T))
            b_ub.append(np.zeros(T)); row += T
        else:            # gp_i - gm_i - K_i <= 0
            for i in range(N):
                ub_rows += [row + t, row + t, row + t]
                ub_cols += [idx(i, GP), idx(i, GM), np.full(T, N * nb + i)]
                ub_vals += [np.ones(T), -np.ones(T), -np.ones(T)]
                b_ub.append(np.zeros(T)); row += T
    if feeder is not None:  # sum_i (gp - gm) <= F
        for i in range(N):
            ub_rows += [row + t, row + t]; ub_cols += [idx(i, GP), idx(i, GM)]
            ub_vals += [np.ones(T), -np.ones(T)]
        b_ub.append(np.full(T, float(feeder))); row += T
    A_ub = None
    if row:
        A_ub = sp.csr_matrix((np.concatenate(ub_vals), (np.concatenate(ub_rows), np.concatenate(ub_cols))),
                             shape=(row, n))
        b_ub = np.concatenate(b_ub)
    else:
        b_ub = None

    res = linprog(cost, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=np.column_stack([lb, ub]),
                  method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP not solved ({scenario}): status {res.status}, {res.message}")
    z = res.x
    get = lambda var: np.vstack([z[idx(i, var)] for i in range(N)])
    K = z[N * nb:] if n_peak else np.zeros(1 if group_peak else N)
    return Solution(scenario=scenario, p=p, q=q, d=d, s=s, battery=battery, lam=lam, group_peak=group_peak,
                    c=get(C), x=get(X), e=get(E_), gp=get(GP), gm=get(GM), u=get(U), K=np.asarray(K),
                    status=res.message, extra={"objective": float(res.fun), "solver": "scipy.optimize.linprog/HiGHS",
                                               "scipy": scipy.__version__})


def solve_independent(p, q, d, s, battery: Battery, lam: float = 0.0, scenario: str = "") -> Solution:
    """Each household solves its own problem (S1-S3, SPEC §5): N separate LPs, results stacked."""
    d, s = np.atleast_2d(d), np.atleast_2d(s)
    parts = [solve_block(p, q, d[i:i + 1], s[i:i + 1], battery, lam=lam, group_peak=False, scenario=scenario)
             for i in range(d.shape[0])]
    cat = lambda name: np.vstack([getattr(sol, name) for sol in parts])
    return Solution(scenario=scenario, p=parts[0].p, q=parts[0].q, d=cat("d"), s=cat("s"), battery=battery, lam=lam,
                    group_peak=False, c=cat("c"), x=cat("x"), e=cat("e"), gp=cat("gp"), gm=cat("gm"), u=cat("u"),
                    K=np.concatenate([sol.K for sol in parts]), status="; ".join(sorted({x.status for x in parts})),
                    extra={"objective": float(sum(x.extra["objective"] for x in parts)), "solver": parts[0].extra["solver"],
                           "scipy": parts[0].extra["scipy"]})
