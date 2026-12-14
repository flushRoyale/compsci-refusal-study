"""Compare the project's Program A (Python, vpp/python/program_a.py) with the R-side analysis
(vpp/analysis/program_a/) on the R side's definitions, so the two methodologies are comparable.

1. Grid: program_a_grid.csv vs vpp/analysis/program_a/program_a.csv, rows keyed on
   (market, alpha, discount_rate, upfront_usd). Dollar and share columns pass when
   |py - r| <= max($1e-4, 1e-6 |r|) (SPEC §8 rule, T7 tolerances); payback columns must match as
   text after rounding numbers to 6 decimals ("never", "not within 10 years").
2. Risk: summary (r = 0 rows) vs program_a_summary.json "risk": min, max, mean, population SD,
   CV, worst- and best-month worlds, and "covers $500".

Usage (from vpp/python):
    /opt/anaconda3/bin/python3 program_a_compare.py --py ../results/python/<stamp>_program_A
Writes program_a_crosscheck.csv and program_a_crosscheck.json into vpp/results/t7/<date>_program_A/.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
R_DIR = HERE.parent / "analysis" / "program_a"
NUM = ["annual_value_usd", "break_even_upfront_usd", "household_share", "aggregator_margin_usd"]
TXT = ["payback_years", "discounted_payback_years"]
RISK = {"min_usd": "M_min", "max_usd": "M_max", "mean_usd": "M_mean", "population_sd_usd": "M_sd_population",
        "coefficient_of_variation": "cv_population", "worst_month_world_usd": "worst_month_world_undiscounted",
        "best_month_world_usd": "best_month_world_undiscounted",
        "worst_month_covers_base_upfront": "worst_month_covers_500_undiscounted"}


def num(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def txt(v):
    x = num(v)
    if x is None:
        return str(v).strip().lower() if v is not None and not (isinstance(v, float) and pd.isna(v)) else ""
    return f"{round(x, 6):g}"


def close(a, b):
    return abs(a - b) <= max(1e-4, 1e-6 * abs(b))


def compare_grid(py: Path):
    p = pd.read_csv(py / "program_a_grid.csv", dtype=str, keep_default_na=False)
    r = pd.read_csv(R_DIR / "program_a.csv", dtype=str, keep_default_na=False)
    key = lambda x: (x["market"].lower(), float(x["alpha"]), float(x["discount_rate"]), float(x["upfront_usd"]))
    p = {key(x): x for x in p.to_dict("records")}
    r = {key(x): x for x in r.to_dict("records")}
    rows = []
    for k in sorted(set(p) | set(r)):
        if k not in p or k not in r:
            rows.append({"part": "grid", "key": str(k), "column": "", "python": "", "R": "", "passed": False,
                         "note": "row missing on the " + ("Python" if k not in p else "R") + " side"})
            continue
        for c in NUM:
            a, b = num(p[k][c] or None), num(r[k][c] or None)
            ok = (a is None and b is None) or (a is not None and b is not None and close(a, b))
            rows.append({"part": "grid", "key": str(k), "column": c, "python": a, "R": b, "passed": ok,
                         "note": "" if ok else "differs"})
        for c in TXT:
            a, b = txt(p[k][c]), txt(r[k][c])
            rows.append({"part": "grid", "key": str(k), "column": c, "python": a, "R": b, "passed": a == b,
                         "note": "" if a == b else "differs"})
    return rows


def compare_risk(py: Path):
    s = pd.read_csv(py / "program_a_summary.csv")
    s = s[s.battery.str.startswith("base") & (s.discount_rate == 0)]
    j = json.loads((R_DIR / "program_a_summary.json").read_text())["results"]
    rows = []
    for _, x in s.iterrows():
        rr = j[x.market.lower()][f"{x.alpha:g}"]["risk"]
        for rk, pk in RISK.items():
            a, b = x[pk], rr[rk]
            if isinstance(b, bool):
                ok = bool(a) == b
            elif b is None:
                ok = a is None or pd.isna(a)
            else:
                ok = close(float(a), float(b))
            rows.append({"part": "risk", "key": f"({x.market.lower()}, {x.alpha:g})", "column": rk,
                         "python": a, "R": b, "passed": ok, "note": "" if ok else "differs"})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--py", required=True, help="vpp/results/python/<stamp>_program_A")
    ap.add_argument("--out", default=str(HERE.parent / "results" / "t7" / f"{date.today():%Y%m%d}_program_A"))
    a = ap.parse_args(argv)
    py = Path(a.py)
    df = pd.DataFrame(compare_grid(py) + compare_risk(py))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "program_a_crosscheck.csv", index=False)
    g = df[df.part == "grid"]
    numeric = g[g.column.isin(NUM)].dropna(subset=["python", "R"])
    worst_rel = float(((numeric.python.astype(float) - numeric.R.astype(float)).abs()
                       / numeric.R.astype(float).abs().clip(lower=1e-12)).max())
    summary = {"python_source": py.name, "r_source": "vpp/analysis/program_a/",
               "grid_rows": int(g.key.nunique()), "grid_values": len(g), "grid_failed": int((~g.passed).sum()),
               "risk_values": int((df.part == "risk").sum()), "risk_failed": int((~df[df.part == "risk"].passed).sum()),
               "max_relative_difference_numeric": worst_rel, "passed": bool(df.passed.all())}
    (out / "program_a_crosscheck.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    if not df.passed.all():
        print(df[~df.passed].to_string(index=False))
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
