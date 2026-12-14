"""T10 for the R side (SPEC v1.0.1 §8): a clean rerun of a commit from raw data, compared with what is committed.

Run from the repo root:
    /opt/anaconda3/bin/python3 vpp/analysis/t10_r_rerun.py COMMIT WORKDIR

Steps, in a fresh clone of COMMIT inside WORKDIR (the main checkout is only read):
 1. delete the clean prices and re-clean them offline from vpp/data/raw/ (get_caiso.py, get_nyiso.py); compare bytes;
 2. run the R tests (testthat);
 3. delete the shared-profile R results and rerun them: run.R for alpha 0, 0.5, 1 and both markets, and the
    two reserve runs; compare every summary.csv, value.csv, tests.csv and dispatch.csv cell with the committed copy
    (numbers within 1e-9, text exact; run folders are matched on their name after the time stamp);
 4. rerun T7 (adapter + vpp/python/t7_compare.py) and the R-side Program A, and compare with the committed outputs.
Writes t10_r_checks.csv and t10_r_summary.json to vpp/results/t10_R/<UTC stamp>/ in the main checkout.
"""
import csv
import datetime as dt
import json
import shutil
import subprocess
import sys
from pathlib import Path

MAIN = Path(__file__).resolve().parents[2]
PY = "/opt/anaconda3/bin/python3"
RS = "/opt/anaconda3/envs/vpp-r/bin/Rscript"
MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
commit, work = sys.argv[1], Path(sys.argv[2]).resolve()
stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
out = MAIN / "vpp/results/t10_R" / stamp
out.mkdir(parents=True)
log = open(out / "t10_r_log.txt", "w")
checks = []


def sh(cmd, cwd):
    log.write("$ " + " ".join(map(str, cmd)) + f"   (in {cwd})\n"); log.flush()
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log.write(r.stdout[-4000:] + f"\n[exit {r.returncode}]\n"); log.flush()
    return r


def check(kind, item, ok, detail=""):
    checks.append({"kind": kind, "item": item, "passed": bool(ok), "detail": detail})


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def cmp_csv(a, b, label, tol=1e-9):
    ra, rb = list(csv.reader(open(a, newline=""))), list(csv.reader(open(b, newline="")))
    if len(ra) != len(rb):
        return check("result", label, False, f"rows {len(ra)} vs {len(rb)}")
    worst, bad = 0.0, 0
    for x, y in zip(ra, rb):
        if len(x) != len(y):
            bad += 1; continue
        for p, q in zip(x, y):
            fp, fq = num(p), num(q)
            if fp is not None and fq is not None:
                d = abs(fp - fq); worst = max(worst, d)
                if d > tol * max(1.0, abs(fq)): bad += 1
            elif p != q:
                bad += 1
    check("result", label, bad == 0, f"max abs diff {worst:.3g}; cells differing {bad}")


if work.exists():
    shutil.rmtree(work)
work.mkdir(parents=True)
clone = work / "repo"
sh(["git", "clone", "--quiet", str(MAIN), str(clone)], work)
r = sh(["git", "-c", "advice.detachedHead=false", "checkout", "--quiet", commit], clone)
check("setup", f"clone at {commit}", r.returncode == 0)

# 1. prices from raw
clean = clone / "vpp/data/clean"
for f in clean.glob("*.csv"):
    f.unlink()
r1 = sh([PY, "vpp/data/get_caiso.py", "clean", *MONTHS], clone)
r2 = sh([PY, "vpp/data/get_nyiso.py", "clean", "--zone", "N.Y.C.", *MONTHS], clone)
check("prices", "re-clean from raw", r1.returncode == 0 and r2.returncode == 0)
for f in sorted((MAIN / "vpp/data/clean").glob("*.csv")):
    g = clean / f.name
    check("prices", f.name, g.exists() and g.read_bytes() == f.read_bytes(), "byte-identical" if g.exists() else "missing")

# 2. R tests
r = sh([RS, "--vanilla", "-e", 'res <- as.data.frame(testthat::test_dir("tests/testthat", reporter="silent", stop_on_failure=FALSE)); cat("FAILED", sum(res$failed), "SKIPPED", sum(res$skipped), "OK", sum(res$nb) - sum(res$failed), "\\n")'], clone / "vpp/R")
line = [l for l in r.stdout.splitlines() if l.startswith("FAILED")]
check("tests", "R testthat", r.returncode == 0 and bool(line) and line[-1].split()[1] == "0", line[-1] if line else "no summary")

# 3. rerun shared-profile results
res = clone / "vpp/results/R"
for d in list(res.glob("*_py-profiles-1_*")) + list(res.glob("risk_py-profiles-1_*")):
    shutil.rmtree(d)
for a in ["0", "0.5", "1"]:
    for m in ["sf", "nyc"]:
        r = sh([RS, "--vanilla", "vpp/R/run.R", "--market", m, "--month", "all", "--profiles", "py-profiles-1", "--alpha", a], clone)
        check("runs", f"run.R {m} alpha {a}", r.returncode == 0)
for m, mo in [("sf", "2026-04"), ("nyc", "2026-07")]:
    r = sh([RS, "--vanilla", "vpp/R/run-risk.R", m, mo, str(res / f"risk_py-profiles-1_{m}_{mo}"), "py-profiles-1"], clone)
    check("runs", f"run-risk.R {m} {mo}", r.returncode == 0)


def tail(name):
    return name.split("_py-profiles-1_", 1)[1] if "_py-profiles-1_" in name else name


old = {tail(d.name): d for d in (MAIN / "vpp/results/R").glob("*_py-profiles-1_a*")}
new = {tail(d.name): d for d in res.glob("*_py-profiles-1_a*")}
check("runs", "same set of run folders", set(old) == set(new), f"{len(old)} committed, {len(new)} rerun")
for k in sorted(set(old) & set(new)):
    for f in ["summary.csv", "value.csv", "tests.csv", "dispatch.csv"]:
        cmp_csv(old[k] / f, new[k] / f, f"{k}/{f}")
for m, mo in [("sf", "2026-04"), ("nyc", "2026-07")]:
    for f in ["summary.csv", "daily.csv", "hourly.csv"]:
        cmp_csv(MAIN / f"vpp/results/R/risk_py-profiles-1_{m}_{mo}/{f}", res / f"risk_py-profiles-1_{m}_{mo}/{f}", f"risk_{m}_{mo}/{f}")

# 4. T7 and Program A on the rerun
comb = work / "r_combined"
r = sh([PY, "vpp/analysis/t7_combine_r.py", str(comb)], clone)
pairs = []
for m in ["SF", "NYC"]:
    for mo in MONTHS:
        pairs += ["--pair", f"../results/python/20261213T090325Z_{m}_{mo}", str(comb / f"{m}_{mo}")]
r = sh([PY, "t7_compare.py", *pairs, "--out", str(work / "t7")], clone / "vpp/python")
t7 = json.loads((work / "t7/t7_summary.json").read_text()) if (work / "t7/t7_summary.json").exists() else {}
check("T7", "T7 on the rerun", t7.get("passed") is True, f"{t7.get('t7_rows')} rows, {t7.get('t7_failed')} failed")
r = sh([PY, "vpp/analysis/program_a/program_a.py"], clone)
check("programA", "program_a.py runs", r.returncode == 0)
cmp_csv(MAIN / "vpp/analysis/program_a/program_a.csv", clone / "vpp/analysis/program_a/program_a.csv", "program_a.csv")

with open(out / "t10_r_checks.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["kind", "item", "passed", "detail"], lineterminator="\n")
    w.writeheader(); w.writerows(checks)
summary = {"commit": commit, "utc": stamp, "checks": len(checks), "failed": sum(not c["passed"] for c in checks),
           "passed": all(c["passed"] for c in checks)}
(out / "t10_r_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
print(json.dumps(summary)); print("written to", out)
sys.exit(0 if summary["passed"] else 1)
