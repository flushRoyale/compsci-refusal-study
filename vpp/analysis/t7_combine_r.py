"""T7 adapter: merge R's one-folder-per-alpha runs into one folder per market-month, in the layout
Ian's vpp/python/t7_compare.py reads (summary.csv keyed by scenario + alpha; value.csv by alpha + beta).

R writes one run folder per alpha and no alpha column (vpp/R/run.R --alpha A). Python writes all
alphas in one folder. This script changes no number: it copies rows and adds the alpha column.
S1 and S4 do not depend on alpha, so they are written once with a blank alpha (as Python does),
after checking that the three R folders give identical values for them.

Run from the repo root:
    /opt/anaconda3/bin/python3 vpp/analysis/t7_combine_r.py OUT_DIR
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "vpp/results/R"
ALPHAS = ["0", "0.5", "1"]
MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
ALPHA_FREE = {"S1", "S4"}

out_root = Path(sys.argv[1]).resolve()
manifest = []
for mkt in ("sf", "nyc"):
    for month in MONTHS:
        summ, vals, src = [], [], {}
        alpha_free = {}
        for a in ALPHAS:
            hits = sorted(RES.glob(f"*_py-profiles-1_a{a}_{mkt}_{month}"))
            if len(hits) != 1:
                sys.exit(f"expected one R folder for {mkt} {month} alpha {a}, found {len(hits)}")
            d = hits[0]
            meta = json.loads((d / "run.json").read_text())
            if float(meta["alpha"]) != float(a) or meta.get("profiles") != "py-profiles-1":
                sys.exit(f"{d.name}: run.json alpha/profiles do not match the folder name")
            src[a] = d.name
            with open(d / "summary.csv", newline="") as f:
                for row in csv.DictReader(f):
                    sc = row["scenario"]
                    if sc in ALPHA_FREE:
                        prev = alpha_free.setdefault(sc, row)
                        if prev["total_cost"] != row["total_cost"]:
                            sys.exit(f"{mkt} {month} {sc}: total_cost differs across alpha folders")
                        continue
                    summ.append({"scenario": sc, "alpha": str(float(a)), **{k: v for k, v in row.items() if k != "scenario"}})
            with open(d / "value.csv", newline="") as f:
                for row in csv.DictReader(f):
                    vals.append(row)
        rows = [{"scenario": sc, "alpha": "", **{k: v for k, v in r.items() if k != "scenario"}} for sc, r in sorted(alpha_free.items())] + summ
        od = out_root / f"{mkt.upper()}_{month}"
        od.mkdir(parents=True, exist_ok=True)
        for name, data in (("summary.csv", rows), ("value.csv", vals)):
            cols = list(dict.fromkeys(k for r in data for k in r))
            with open(od / name, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
                w.writeheader()
                w.writerows(data)
        (od / "sources.json").write_text(json.dumps({"r_run_folders": src}, indent=1) + "\n")
        manifest.append(f"{mkt.upper()}_{month}")
print("combined", len(manifest), "market-months into", out_root)
