"""Cross-check Program A: R-side numbers vs Python-side numbers, computed independently.

Run from the repo root:
    /opt/anaconda3/bin/python3 vpp/analysis/program_a_crosscheck.py

Rows are matched on (market, alpha, discount_rate, upfront_usd). Dollar and share columns pass
when |py - r| <= max(1e-4, 1e-6 * |r|) (the SPEC tolerance rule); payback columns must match
exactly as text after normalising numbers (both sides read "never" or a value). Writes
vpp/analysis/program_a_crosscheck.csv and prints a summary. Exit code 1 if any row fails.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1].parent
R = ROOT / "vpp/analysis/program_a/program_a.csv"
PY = ROOT / "vpp/analysis/program_a_python/program_a_py.csv"
OUT = ROOT / "vpp/analysis/program_a_crosscheck.csv"
NUM = ["annual_value_usd", "break_even_upfront_usd", "household_share", "aggregator_margin_usd"]
TXT = ["payback_years", "discounted_payback_years"]


def key(row):
    return (row["market"].lower(), float(row["alpha"]), float(row["discount_rate"]), float(row["upfront_usd"]))


def num(v):
    v = (v or "").strip()
    try:
        return float(v)
    except ValueError:
        return None


def norm(v):
    x = num(v)
    if x is None:
        return (v or "").strip().lower()
    return round(x, 6)


r_rows = {key(x): x for x in csv.DictReader(open(R, newline=""))}
p_rows = {key(x): x for x in csv.DictReader(open(PY, newline=""))}
fails, worst, out = 0, 0.0, []
for k in sorted(set(r_rows) | set(p_rows)):
    r, p = r_rows.get(k), p_rows.get(k)
    if r is None or p is None:
        fails += 1
        out.append([*k, "missing on " + ("R" if r is None else "Python"), "", "fail"])
        continue
    bad = []
    for c in NUM:
        a, b = num(p[c]), num(r[c])
        if a is None and b is None:
            continue
        if a is None or b is None:
            bad.append(c)
            continue
        d = abs(a - b)
        worst = max(worst, d if c != "household_share" else 0.0)
        if d > max(1e-4, 1e-6 * abs(b)):
            bad.append(c)
    for c in TXT:
        if norm(p[c]) != norm(r[c]):
            bad.append(c)
    fails += bool(bad)
    out.append([*k, ";".join(bad), "", "fail" if bad else "pass"])

with open(OUT, "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["market", "alpha", "discount_rate", "upfront_usd", "failed_columns", "note", "result"])
    w.writerows(out)
print(f"rows compared: {len(out)}, failed: {fails}, largest dollar difference: {worst:.3e}")
sys.exit(1 if fails else 0)
