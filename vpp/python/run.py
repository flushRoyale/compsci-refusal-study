"""Run S1-S4 and S4n for one or more market-months and write outputs in the SPEC v1.0.1 §9 format.

Usage (from vpp/python):
    /opt/anaconda3/bin/python3 run.py --market SF --months 2026-04 2026-06 2026-07 2026-08 2026-10
    /opt/anaconda3/bin/python3 run.py --synthetic          # small labelled synthetic dry run
"""
from __future__ import annotations

import argparse
import json
import platform
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy

from vpp_py.accounting import summary_row, value_row
from vpp_py.checks import check_T1, check_T2, check_T3, check_T11
from vpp_py.data import DEFAULT_SEED, GENERATOR_VERSION, ROOT, load_prices, make_profiles
from vpp_py.model import Battery
from vpp_py.scenarios import run_scenario

SPEC_VERSION = "1.0.1"
ALPHAS = (0.0, 0.5, 1.0)
BETAS = (0.0, 0.25, 0.5)
SIGNUP = 500.0
B_MIN = 100.0
N_DISPATCH = 3
REL6 = 1e-6


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def s2_closed_form(p, q, d, s) -> float:
    """SPEC v1.0.1 T5 closed form for S2 at lambda = 0."""
    pos = p >= 0
    c = np.where(pos, p * np.maximum(d - s, 0) - np.maximum(q, 0) * np.maximum(s - d, 0), p * d)
    return float(c.sum())


def close(a, b, rel=REL6, abs_=1e-9):
    return abs(a - b) <= max(abs_, rel * abs(b))


def run_one(label, market, p, timestamps, d, s, battery, lam, out_dir, meta):
    t0 = time.time()
    tests, summary, sols = [], [], {}

    def record(test_id, scenario, ok, detail):
        tests.append({"test_id": test_id, "scenario": scenario, "passed": bool(ok), "detail": detail})

    def solve(name, alpha):
        sol = run_scenario(name, p, d, s, battery, alpha=alpha, lam=lam, B_min=B_MIN)
        tag = name if name in ("S1", "S4") else f"{name}@alpha={alpha:g}"
        for chk, tid in ((check_T1, "T1"), (check_T2, "T2"), (check_T3, "T3"), (check_T11, "T11")):
            ok, detail = chk(sol)
            record(tid, tag, ok, detail)
        row = summary_row(sol, B_min=B_MIN)
        row["alpha"] = "" if name in ("S1", "S4") else alpha
        summary.append(row)
        sols[(name, alpha)] = sol
        return sol

    solve("S1", 0.0)
    solve("S4", 0.0)
    for a in ALPHAS:
        for name in ("S2", "S3", "S4n"):
            solve(name, a)
        q = sols[("S2", a)].q
        # T5: closed form for S2 (lambda = 0 only) and S3 with E = 0 equals S2
        if lam == 0:
            cf = s2_closed_form(p, q, d, s)
            record("T5", f"S2@alpha={a:g}", close(sols[("S2", a)].total_cost, cf),
                   f"LP {sols[('S2', a)].total_cost:.6f} vs closed form {cf:.6f}")
        s3e0 = run_scenario("S3", p, d, s, Battery(E=0.0, P=battery.P, eta_c=battery.eta_c, eta_d=battery.eta_d,
                                                    r=battery.r, e0=0.0), alpha=a, lam=lam)
        record("T5", f"S3(E=0)@alpha={a:g}", close(s3e0.total_cost, sols[("S2", a)].total_cost),
               f"S3(E=0) {s3e0.total_cost:.6f} vs S2 {sols[('S2', a)].total_cost:.6f}")
        if lam == 0:
            c3, c4n = sols[("S3", a)].total_cost, sols[("S4n", a)].total_cost
            record("T6", f"S4n@alpha={a:g}", close(c4n, c3, rel=1e-6, abs_=1e-9),
                   f"S4n {c4n:.6f} vs sum of S3 {c3:.6f}")

    N, T = d.shape
    values = []
    for a in ALPHAS:
        for b in BETAS:
            row = value_row(sols[("S3", a)].total_cost, sols[("S4n", a)].total_cost, sols[("S4", 0.0)].total_cost,
                            N=N, hours=T, alpha=a, beta=b, signup=SIGNUP)
            ok = close(row["coordination_value"] + row["market_access_value"], row["total_value"], abs_=1e-9) and \
                close(row["household_payment_year"] + row["aggregator_margin_year"], row["value_per_household_year"], abs_=1e-9)
            record("T12", f"alpha={a:g},beta={b:g}", ok, "coordination + market access = total; payment + margin = v")
            values.append(row)

    # dispatch sample
    disp = []
    ts = pd.DatetimeIndex(timestamps)
    for (name, a), sol in sols.items():
        if name in ("S2", "S3", "S4n") and a != 0.0:
            continue
        for i in range(min(N_DISPATCH, N)):
            disp.append(pd.DataFrame({
                "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "scenario": name,
                "alpha": "" if name in ("S1", "S4") else a, "household": i,
                "p": p, "q": sol.q, "demand": sol.d[i], "solar": sol.s[i], "charge": sol.c[i],
                "discharge": sol.x[i], "soc": sol.e[i], "grid_import": sol.gp[i], "grid_export": sol.gm[i],
                "curtailed": sol.u[i]}))

    out_dir.mkdir(parents=True, exist_ok=True)
    cols = ["scenario", "alpha", "strategy", "stress", "total_cost", "energy_cost", "peak_cost", "peak_kW", "export_kWh",
            "curtailed_kWh", "simultaneous_hours", "below_min_bid_hours", "cvar95", "worst_case"]
    pd.DataFrame(summary)[cols].to_csv(out_dir / "summary.csv", index=False)
    pd.DataFrame(values).to_csv(out_dir / "value.csv", index=False)
    pd.concat(disp).to_csv(out_dir / "dispatch.csv", index=False)
    pd.DataFrame(tests).to_csv(out_dir / "tests.csv", index=False)
    run = {
        "run_id": out_dir.name, "label": label, "market": market, "spec_version": SPEC_VERSION,
        "implementation": "python", "hours": T, "N": N,
        "first_hour_utc": ts[0].strftime("%Y-%m-%dT%H:%M:%SZ"), "last_hour_utc": ts[-1].strftime("%Y-%m-%dT%H:%M:%SZ"),
        "battery": battery.__dict__ | {"e0_used": battery.start}, "lambda": lam, "alphas": ALPHAS, "betas": BETAS,
        "signup": SIGNUP, "B_min": B_MIN,
        "profiles": meta, "seed": meta.get("seed"),
        "simultaneous_household_hours": {f"{r['scenario']}@{r['alpha']}": r["_simultaneous_household_hours"] for r in summary},
        "solver": "scipy.optimize.linprog method=highs", "scipy": scipy.__version__, "numpy": np.__version__,
        "pandas": pd.__version__, "python": platform.python_version(),
        "wall_time_s": round(time.time() - t0, 2), "git_commit": git_commit(),
        "tests_passed": int(sum(t["passed"] for t in tests)), "tests_total": len(tests),
        "notes": "Demand and solar are SYNTHETIC (Python generator, see vpp/python/PROFILES.md). Wholesale prices are real.",
    }
    (out_dir / "run.json").write_text(json.dumps(run, indent=2, default=str))
    return run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--market", choices=["SF", "NYC"])
    ap.add_argument("--months", nargs="*", default=[])
    ap.add_argument("--N", type=int, default=100)
    ap.add_argument("--lam", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=DEFAULT_SEED)
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--E", type=float, default=10.0, help="battery kWh (SPEC default 10)")
    ap.add_argument("--P", type=float, default=5.0, help="battery kW (SPEC default 5)")
    ap.add_argument("--tag", default="", help="suffix for the run folder, e.g. pw3")
    ap.add_argument("--stamp", default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    args = ap.parse_args()
    base = ROOT / "results" / "python"
    battery = Battery(E=args.E, P=args.P)
    suffix = f"_{args.tag}" if args.tag else ""

    if args.synthetic:
        T = 72
        ts = pd.date_range("2026-07-01T07:00:00Z", periods=T, freq="h")
        hours = (np.arange(T) + 0) % 24
        p = 0.05 + 0.04 * np.sin((hours - 13) / 24 * 2 * np.pi)
        p[[12, 13]] = [-0.01, -0.02]
        d, s, meta = make_profiles("SF", pd.Series(ts), N=args.N, seed=args.seed)
        meta["prices"] = "SYNTHETIC sine prices with two negative hours"
        run = run_one("synthetic", "SF", p, ts, d, s, battery, args.lam, base / f"{args.stamp}_synthetic", meta)
        print(json.dumps({k: run[k] for k in ("run_id", "tests_passed", "tests_total", "wall_time_s")}))
        return

    for month in args.months:
        pr = load_prices(args.market, month)
        d, s, meta = make_profiles(args.market, pr["timestamp"], N=args.N, seed=args.seed)
        meta["prices"] = f"vpp/data/clean/{month}_* ({args.market})"
        out = base / f"{args.stamp}_{args.market}_{month}{suffix}"
        run = run_one(f"{args.market} {month}{suffix}", args.market, pr["p"].to_numpy(), pr["timestamp"], d, s, battery,
                      args.lam, out, meta)
        print(json.dumps({k: run[k] for k in ("run_id", "tests_passed", "tests_total", "wall_time_s")}))


if __name__ == "__main__":
    main()
