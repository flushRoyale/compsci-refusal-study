"""T10 reproducibility check for the Python side (SPEC v1.0.1 §8): a clean run from raw data and
code regenerates every published Python number.

Steps, in a fresh clone of the given commit (nothing in the working repo is changed):
 1. delete the cleaned prices, the Python results and the shared synthetic profiles;
 2. re-clean prices offline from vpp/data/raw/ with get_caiso.py and get_nyiso.py;
 3. run the data tests and the Python tests;
 4. rerun the base runs, the Powerwall 3 sensitivity, the Q8 cycling bound and the profile export;
 5. compare everything regenerated with the committed copies.

Prices and profiles must match exactly. Result numbers must match to rel 1e-9 / abs 1e-9
(the same code and solver should give the same bits; the tolerance only absorbs float printing).

Usage (from vpp/python):
    /opt/anaconda3/bin/python3 t10_rerun.py --workdir /path/to/empty/scratch/dir [--commit HEAD]
"""
from __future__ import annotations

import argparse
import gzip
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

PY = sys.executable
MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
BASE, PW3 = "20261213T090325Z", "20261213T095505Z"   # published stamps
REL = ABS = 1e-9
SKIP_COLS = set()                                      # every column is compared


def sh(cmd, cwd, log):
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    log.append({"cmd": " ".join(map(str, cmd)), "cwd": str(cwd), "rc": r.returncode,
                "seconds": round(time.time() - t0, 1), "tail": (r.stdout + r.stderr)[-600:]})
    print(f"[{r.returncode}] {log[-1]['seconds']:>7}s  {' '.join(map(str, cmd))}", flush=True)
    if r.returncode != 0:
        raise SystemExit(f"command failed: {cmd}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def same_frame(a: Path, b: Path) -> tuple[bool, str]:
    """Same columns, same rows in order; numbers within REL/ABS, other cells equal."""
    x = pd.read_csv(a, dtype=str, keep_default_na=False)
    y = pd.read_csv(b, dtype=str, keep_default_na=False)
    if list(x.columns) != list(y.columns) or x.shape != y.shape:
        return False, f"shape/columns differ: {x.shape} vs {y.shape}"
    worst, where = 0.0, ""
    for c in x.columns:
        if c in SKIP_COLS:
            continue
        for i, (u, v) in enumerate(zip(x[c], y[c])):
            if u == v:
                continue
            try:
                fu, fv = float(u), float(v)
            except ValueError:
                return False, f"{c} row {i}: {u!r} vs {v!r}"
            d = abs(fu - fv)
            if d > max(ABS, REL * abs(fv)):
                return False, f"{c} row {i}: {fu!r} vs {fv!r}"
            if d > worst:
                worst, where = d, f"{c} row {i}"
    return True, f"max abs diff {worst:.3g}" + (f" at {where}" if where else "")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", required=True)
    ap.add_argument("--commit", default="HEAD")
    a = ap.parse_args(argv)

    src = Path(__file__).resolve().parents[2]          # repo root
    work = Path(a.workdir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    clone = work / "repo"
    if clone.exists():
        raise SystemExit(f"{clone} exists; use an empty workdir")
    log, checks = [], []
    commit = subprocess.check_output(["git", "rev-parse", a.commit], cwd=src, text=True).strip()
    sh(["git", "clone", "--quiet", "--no-local", str(src), str(clone)], work, log)
    sh(["git", "checkout", "--quiet", commit], clone, log)

    vpp, pyd = clone / "vpp", clone / "vpp" / "python"
    # 1. delete derived files
    for f in (vpp / "data" / "clean").glob("*.csv"):
        f.unlink()
    for d in (vpp / "results" / "python").iterdir():
        subprocess.run(["rm", "-rf", str(d)], check=True)
    subprocess.run(["rm", "-rf", str(vpp / "data" / "synthetic" / "py-profiles-1")], check=True)

    # 2. re-clean prices from raw (offline)
    sh([PY, "vpp/data/get_caiso.py", "clean", *MONTHS], clone, log)
    sh([PY, "vpp/data/get_nyiso.py", "clean", "--zone", "N.Y.C.", *MONTHS], clone, log)
    for f in sorted((src / "vpp" / "data" / "clean").glob("*.csv")):
        new = vpp / "data" / "clean" / f.name
        ok = new.exists() and new.read_bytes() == f.read_bytes()
        checks.append({"item": f"clean/{f.name}", "passed": ok, "detail": "byte-identical" if ok else "differs or missing"})

    # 3. tests
    out = sh([PY, "-m", "pytest", "-q", "vpp/data/tests"], clone, log)
    checks.append({"item": "pytest vpp/data/tests", "passed": True, "detail": out.strip().splitlines()[-1]})

    # 4. rerun (results need to exist before the Python tests that read a published run)
    for m in ("SF", "NYC"):
        sh([PY, "run.py", "--market", m, "--months", *MONTHS, "--stamp", BASE], pyd, log)
        sh([PY, "run.py", "--market", m, "--months", *MONTHS, "--E", "13.5", "--P", "11.5",
            "--tag", "pw3", "--stamp", PW3], pyd, log)
    sh([PY, "q8_cycling.py", "--stamp", BASE], pyd, log)
    sh([PY, "export_profiles.py"], pyd, log)
    out = sh([PY, "-m", "pytest", "-q"], pyd, log)
    checks.append({"item": "pytest vpp/python", "passed": True, "detail": out.strip().splitlines()[-1]})

    # 5. compare with the committed copies
    pub_root, new_root = src / "vpp" / "results" / "python", vpp / "results" / "python"
    published = sorted(d for d in pub_root.iterdir() if d.is_dir() and d.name.startswith((BASE, PW3)))
    for d in published:
        for f in sorted(d.glob("*.csv")):
            n = new_root / d.name / f.name
            ok, detail = same_frame(n, f) if n.exists() else (False, "not regenerated")
            checks.append({"item": f"results/{d.name}/{f.name}", "passed": ok, "detail": detail})
        if (d / "run.json").exists() and (new_root / d.name / "run.json").exists():
            pj, nj = json.loads((d / "run.json").read_text()), json.loads((new_root / d.name / "run.json").read_text())
            keys = [k for k in ("tests_passed", "tests_total", "simultaneous_household_hours", "battery", "profiles",
                                "hours", "N", "first_hour_utc", "last_hour_utc") if k in pj]
            bad = [k for k in keys if pj.get(k) != nj.get(k)]
            checks.append({"item": f"results/{d.name}/run.json", "passed": not bad,
                           "detail": f"keys compared: {', '.join(keys)}" + (f"; differ: {bad}" if bad else "")})
    for f in sorted((src / "vpp" / "data" / "synthetic" / "py-profiles-1").iterdir()):
        n = vpp / "data" / "synthetic" / "py-profiles-1" / f.name
        if f.suffix == ".gz":     # gzip headers carry a timestamp: compare the decompressed bytes
            ok = n.exists() and gzip.decompress(n.read_bytes()) == gzip.decompress(f.read_bytes())
        else:
            ok = n.exists() and n.read_bytes() == f.read_bytes()
        checks.append({"item": f"synthetic/py-profiles-1/{f.name}", "passed": ok,
                       "detail": "identical content" if ok else "differs or missing"})

    df = pd.DataFrame(checks)
    summary = {"date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "commit": commit,
               "python": sys.version.split()[0], "checks": len(df), "failed": int((~df.passed).sum()),
               "passed": bool(df.passed.all()), "workdir": "scratch clone (not kept)"}
    print(json.dumps(summary, indent=2))
    if not df.passed.all():
        print(df[~df.passed].to_string(index=False))
    df.to_csv(work / "t10_checks.csv", index=False)
    (work / "t10_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    text = json.dumps(log, indent=2).replace(str(work), "<workdir>").replace(str(src), "<repo>")
    (work / "t10_log.json").write_text(text + "\n")              # no local paths in the saved log
    return 0 if summary["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
