"""Write the Python synthetic demand/solar profiles to vpp/data/synthetic/<generator>/ so both
implementations can read identical inputs (needed for T7). Usage: python export_profiles.py"""
import json
import pandas as pd
from vpp_py.data import DEFAULT_SEED, GENERATOR_VERSION, ROOT, load_prices, make_profiles

MONTHS = ["2026-04", "2026-06", "2026-07", "2026-08", "2026-10"]
out = ROOT / "data" / "synthetic" / GENERATOR_VERSION
out.mkdir(parents=True, exist_ok=True)
for market in ("SF", "NYC"):
    for month in MONTHS:
        pr = load_prices(market, month)
        d, s, meta = make_profiles(market, pr["timestamp"], N=100, seed=DEFAULT_SEED)
        N, T = d.shape
        ts = pr["timestamp"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        df = pd.DataFrame({"timestamp": list(ts) * N, "household": [i for i in range(N) for _ in range(T)],
                           "demand_kwh": d.reshape(-1).round(6), "solar_kwh": s.reshape(-1).round(6)})
        df.to_csv(out / f"{market}_{month}.csv.gz", index=False, compression="gzip")
        (out / f"{market}_{month}.json").write_text(json.dumps(meta, indent=1))
print(out)
