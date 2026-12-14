"""T7 cross-language comparison (SPEC v1.0.1 §8): R and Python `total_cost` agree for every
scenario, |py - r| <= max(abs_tol, rel_tol * |r|), rel_tol 1e-6, abs_tol 1e-4 $.

Written from the SPEC §9 output format only; no R output was opened to write it (BRIEF §4).

Pass/fail uses `total_cost` only (SPEC T7: an LP can have several optimal plans, so dispatch,
export and curtailment may differ). The other summary.csv and value.csv numbers are compared too
and reported as `info` rows, which never fail the test.

Usage (from vpp/python):
    # one pair of run folders
    /opt/anaconda3/bin/python3 t7_compare.py --pair PY_RUN_DIR R_RUN_DIR [--pair ...] --out DIR
    # every Python run with a stamp, paired with the R run folder ending in _<market>_<month>
    /opt/anaconda3/bin/python3 t7_compare.py --py-stamp 20261213T090325Z --r-root ../results/R --out DIR
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

REL_TOL = 1e-6
ABS_TOL = 1e-4
SUMMARY_INFO = ["energy_cost", "peak_cost", "peak_kW", "export_kWh", "curtailed_kWh"]
VALUE_INFO = ["coordination_value", "market_access_value", "total_value", "value_per_household_year",
              "household_payment_year", "aggregator_margin_year"]
BLANK = {"", "na", "nan", "none", "null"}


def norm_key(v):
    """Blank / NA -> None; numbers -> float rounded to 9 places, so '0.5', 0.5 and '5e-01' match."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    s = str(v).strip()
    if s.lower() in BLANK:
        return None
    try:
        return round(float(s), 9)
    except ValueError:
        return s


def close(a: float, b: float, rel=REL_TOL, abs_=ABS_TOL) -> tuple[bool, float, float]:
    tol = max(abs_, rel * abs(b))
    return abs(a - b) <= tol, abs(a - b), tol


def _read(path: Path, required: list[str]) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"{path}: missing SPEC §9 column(s) {missing}; columns are {list(df.columns)}")
    return df


def _index(df: pd.DataFrame, keys: list[str], path: Path) -> dict:
    out = {}
    for _, row in df.iterrows():
        k = tuple(norm_key(row[c]) for c in keys)
        if k in out:
            raise ValueError(f"{path}: duplicate row for {dict(zip(keys, k))}")
        out[k] = row
    return out


def compare_runs(py_dir: Path, r_dir: Path, rel=REL_TOL, abs_=ABS_TOL) -> pd.DataFrame:
    """Return one row per compared number. `kind` is 'T7' (pass/fail) or 'info'."""
    rows = []
    pair = f"{py_dir.name} | {r_dir.name}"

    def add(kind, file, key, column, a, b, ok, diff, tol, note=""):
        rows.append({"pair": pair, "kind": kind, "file": file, "key": key, "column": column,
                     "python": a, "R": b, "abs_diff": diff, "tol": tol, "passed": ok, "note": note})

    for file, keys, main, info in (("summary.csv", ["scenario", "alpha"], "total_cost", SUMMARY_INFO),
                                   ("value.csv", ["alpha", "beta"], None, VALUE_INFO)):
        pf, rf = py_dir / file, r_dir / file
        if not rf.exists():
            add("T7" if main else "info", file, "", "", None, None, main is None, None, None, f"R {file} not found")
            continue
        req = keys + ([main] if main else [])
        p, r = _index(_read(pf, req), keys, pf), _index(_read(rf, req), keys, rf)
        for k in sorted(set(p) | set(r), key=lambda t: tuple("" if x is None else str(x) for x in t)):
            key = ",".join(f"{n}={'' if v is None else v}" for n, v in zip(keys, k))
            if k not in p or k not in r:
                side = "Python" if k not in p else "R"
                add("T7" if main else "info", file, key, main or "", None, None, main is None, None, None,
                    f"row missing on the {side} side")
                continue
            for col, kind in ([(main, "T7")] if main else []) + [(c, "info") for c in info]:
                if col not in p[k] or col not in r[k]:
                    add(kind, file, key, col, None, None, kind == "info", None, None, "column missing on one side")
                    continue
                try:
                    a, b = float(p[k][col]), float(r[k][col])
                except ValueError:
                    add(kind, file, key, col, p[k][col], r[k][col], kind == "info", None, None, "not numeric")
                    continue
                ok, diff, tol = close(a, b, rel, abs_)
                add(kind, file, key, col, a, b, ok if kind == "T7" else True, diff, tol,
                    "" if ok else "differs (info only)" if kind == "info" else "")
    return pd.DataFrame(rows)


def market_month(py_dir: Path) -> tuple[str, str]:
    meta = json.loads((py_dir / "run.json").read_text())
    month = meta["first_hour_utc"]  # e.g. 2026-04-01T07:00:00Z for SF
    label = meta.get("label", "")   # e.g. "SF 2026-04"
    return meta["market"], label.split()[-1] if label else month[:7]


def auto_pairs(py_root: Path, stamp: str, r_root: Path) -> tuple[list, list]:
    pairs, unpaired = [], []
    for py_dir in sorted(py_root.glob(f"{stamp}_*")):
        if not (py_dir / "summary.csv").exists():
            continue
        market, month = market_month(py_dir)
        cands = [d for d in r_root.iterdir() if d.is_dir() and d.name.endswith(f"_{market}_{month}")] if r_root.exists() else []
        if len(cands) == 1:
            pairs.append((py_dir, cands[0]))
        else:
            unpaired.append((py_dir.name, f"{len(cands)} R folders end in _{market}_{month}"))
    return pairs, unpaired


def merge_r_per_alpha(folders: list[Path], out: Path) -> Path:
    """R writes one folder per alpha (alpha in run.json, no alpha column). Merge one market-month's
    folders into the SPEC §9 layout: S2/S3/S4n keyed by alpha, S1 and S4 (alpha-independent) once,
    taken from the lowest alpha. Returns the merged folder and writes r_consistency.csv, which checks
    that S1 and S4 total_cost agree across the alpha folders (rel 1e-9)."""
    out.mkdir(parents=True, exist_ok=True)
    summ, val, cons, src = [], [], [], []
    folders = sorted(folders, key=lambda d: float(json.loads((d / "run.json").read_text())["alpha"]))
    first = {}
    for d in folders:
        a = float(json.loads((d / "run.json").read_text())["alpha"])
        src.append({"alpha": a, "folder": d.name})
        s = pd.read_csv(d / "summary.csv", dtype=str, keep_default_na=False)
        for _, r in s.iterrows():
            sc = r["scenario"]
            if sc in ("S1", "S4"):
                tc = float(r["total_cost"])
                if sc not in first:
                    first[sc] = tc
                    summ.append({**r.to_dict(), "alpha": ""})
                ok, diff, tol = close(tc, first[sc], 1e-9, 1e-9)
                cons.append({"scenario": sc, "alpha_folder": a, "total_cost": tc, "first": first[sc], "passed": ok})
            else:
                summ.append({**r.to_dict(), "alpha": a})
        v = pd.read_csv(d / "value.csv", dtype=str, keep_default_na=False)
        val += v.to_dict("records")
    pd.DataFrame(summ).to_csv(out / "summary.csv", index=False)
    pd.DataFrame(val).to_csv(out / "value.csv", index=False)
    pd.DataFrame(cons).to_csv(out / "r_consistency.csv", index=False)
    pd.DataFrame(src).to_csv(out / "r_sources.csv", index=False)
    return out


def per_alpha_pairs(py_root: Path, stamp: str, r_root: Path, r_glob: str, merged_root: Path):
    groups = {}
    for d in sorted(r_root.glob(r_glob)):
        if (d / "run.json").exists() and (d / "summary.csv").exists():
            j = json.loads((d / "run.json").read_text())
            groups.setdefault((str(j["market"]).upper(), j["month"]), []).append(d)
    pairs, unpaired = [], []
    for py_dir in sorted(py_root.glob(f"{stamp}_*")):
        if not (py_dir / "summary.csv").exists():
            continue
        market, month = market_month(py_dir)
        g = groups.get((market.upper(), month), [])
        if not g:
            unpaired.append((py_dir.name, f"no R folder for {market} {month}"))
            continue
        pairs.append((py_dir, merge_r_per_alpha(g, merged_root / f"R_merged_{market}_{month}")))
    return pairs, unpaired


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pair", nargs=2, action="append", metavar=("PY_DIR", "R_DIR"), default=[])
    ap.add_argument("--py-stamp")
    ap.add_argument("--py-root", default=str(here.parent / "results" / "python"))
    ap.add_argument("--r-root", default=str(here.parent / "results" / "R"))
    ap.add_argument("--rel", type=float, default=REL_TOL)
    ap.add_argument("--abs", dest="abs_", type=float, default=ABS_TOL)
    ap.add_argument("--out", help="folder for t7_comparison.csv and t7_summary.json")
    ap.add_argument("--r-per-alpha", action="store_true",
                    help="R layout: one folder per alpha, alpha in run.json; merged into the §9 layout under --out")
    ap.add_argument("--r-glob", default="*", help="with --r-per-alpha: which R folders to use, e.g. '*py-profiles-1_a*'")
    a = ap.parse_args(argv)

    pairs = [(Path(p), Path(r)) for p, r in a.pair]
    unpaired = []
    if a.py_stamp and a.r_per_alpha:
        if not a.out:
            ap.error("--r-per-alpha needs --out (merged R tables are written there)")
        more, unpaired = per_alpha_pairs(Path(a.py_root), a.py_stamp, Path(a.r_root), a.r_glob, Path(a.out))
        pairs += more
    elif a.py_stamp:
        more, unpaired = auto_pairs(Path(a.py_root), a.py_stamp, Path(a.r_root))
        pairs += more
    if not pairs:
        print("No pairs to compare.", *(f"  unpaired: {n} ({why})" for n, why in unpaired), sep="\n")
        return 2

    df = pd.concat([compare_runs(p, r, a.rel, a.abs_) for p, r in pairs], ignore_index=True)
    t7 = df[df.kind == "T7"]
    n_fail = int((~t7.passed.astype(bool)).sum())
    info_diff = int((df[df.kind == "info"].note == "differs (info only)").sum())
    cons = [pd.read_csv(r / "r_consistency.csv") for _, r in pairs if (r / "r_consistency.csv").exists()]
    r_cons_failed = int((~pd.concat(cons).passed.astype(bool)).sum()) if cons else 0
    summary = {"pairs": len(pairs), "r_alpha_folders_inconsistent": r_cons_failed, "t7_rows": len(t7), "t7_failed": n_fail, "info_rows_differing": info_diff,
               "unpaired_python_runs": [n for n, _ in unpaired], "rel_tol": a.rel, "abs_tol": a.abs_,
               "passed": n_fail == 0 and not unpaired and r_cons_failed == 0}
    print(json.dumps(summary, indent=2))
    if n_fail:
        print(t7[~t7.passed.astype(bool)][["pair", "key", "python", "R", "abs_diff", "tol", "note"]].to_string(index=False))
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        df.to_csv(out / "t7_comparison.csv", index=False)
        (out / "t7_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
