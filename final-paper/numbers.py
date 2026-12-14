"""Build the paper's source ledger from the archived runs (without rerunning models)."""

import csv
import json
from math import fsum
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "vpp/results"
MONTHS = ("04", "06", "07", "08", "10")
ALPHAS = ("0", "0.5", "1")
ANNUAL = "USD/household/year"


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def one(items):
    item, = items
    return item


def read_value(folder, alpha, language):
    path = folder / "value.csv"
    manifest = folder / "run.json"
    run = json.loads(manifest.read_text(encoding="utf-8"))
    profile = run["profiles"] if language == "r" else run["profiles"]["generator"]
    if profile != "py-profiles-1":
        raise ValueError(f"Unexpected profile: {manifest}")
    row = one(row for row in read_csv(path)
              if float(row["alpha"]) == float(alpha) and float(row["beta"]) == 0)
    return row, path, manifest


def main():
    rows = []

    def record(name, value, unit, sources, how):
        rows.append((name, value, unit, " | ".join(
            str(path.relative_to(ROOT)) for path in dict.fromkeys(sources)), how))

    signup_folder = one((RESULTS / "R").glob("*_py-profiles-1_a0_sf_2026-04"))
    signup_row, signup_source, _ = read_value(signup_folder, "0", "r")
    signup = float(signup_row["signup"])
    record("signup", signup, "USD/household", (signup_source,), "signup field")

    monthly_gaps = []
    mean_gaps = []
    coordination = []
    for market in ("sf", "nyc"):
        for alpha in ALPHAS:
            means = {}
            mean_sources = []
            for language in ("r", "python"):
                values = []
                sources = []
                key = f"{language}_{market}_a{alpha}"
                for month in MONTHS:
                    period = f"2026-{month}"
                    if language == "r":
                        folder = one((RESULTS / "R").glob(
                            f"*_py-profiles-1_a{alpha}_{market}_{period}"
                        ))
                    else:
                        folder = RESULTS / "python" / f"20261213T090325Z_{market.upper()}_{period}"
                    row, path, manifest = read_value(folder, alpha, language)
                    value = float(row["value_per_household_year"])
                    values.append(value)
                    sources.append(path)
                    record(f"{key}_{month}", value, ANNUAL, (path, manifest),
                           f"value_per_household_year at alpha={alpha}, beta=0")
                    coordination.append((abs(float(row["coordination_value"])), path))
                means[language] = fsum(values) / len(values)
                mean_sources.extend(sources)
                record(f"{key}_mean", means[language], ANNUAL, sources,
                       f"Unweighted mean of the five monthly annualized values at alpha={alpha}, beta=0")
                if alpha == "0":
                    record(f"{key}_payback", signup / means[language], "years", [signup_source, *sources],
                           "signup row divided by the unrounded five-month mean, beta=0")
                if language == "r":
                    r_values, r_sources = values, sources
                else:
                    monthly_gaps.extend(
                        (abs(r - p), (r_path, p_path))
                        for r, p, r_path, p_path in zip(r_values, values, r_sources, sources, strict=True)
                    )
            mean_gaps.append((abs(means["r"] - means["python"]), mean_sources))

    for key, gaps in (("max_monthly_gap", monthly_gaps), ("max_mean_gap", mean_gaps)):
        record(key, max(value for value, _ in gaps), ANNUAL,
               (path for _, sources in gaps for path in sources),
               "Maximum absolute R minus Python gap across matched annualized values")
    record("max_coordination", max(value for value, _ in coordination), "USD/group/month",
           (path for _, path in coordination), "Maximum absolute coordination_value at beta=0")

    cycle_path = RESULTS / "python/20261213T090325Z_q8_cycling/value_bounds.csv"
    record("cycling_max", max(float(row["max_shift_share_of_value"])
                              for row in read_csv(cycle_path)
                              if row["max_shift_share_of_value"]) * 100,
           "percent", (cycle_path,), "Largest nonblank max_shift_share_of_value times 100")

    for market, period, sign in (("sf", "2026-04", 1), ("nyc", "2026-07", -1)):
        folder = RESULTS / "R" / f"risk_py-profiles-1_{market}_{period}"
        path = folder / "summary.csv"
        manifest = folder / "run.json"
        run = json.loads(manifest.read_text(encoding="utf-8"))
        for strategy in ("R1", "R2"):
            row = one(row for row in read_csv(path)
                      if row["strategy"] == strategy and float(row["multiplier"]) == 1)
            for statistic, column in (("mean", "mean_daily_cost_usd"), ("worst", "worst_day_cost_usd")):
                record(f"risk_{market}_{strategy}_{statistic}", sign * float(row[column]),
                       "USD/fleet/day", (path, manifest),
                       f"{column} at multiplier 1, " + ("cost" if sign == 1 else "negated for net revenue"))
            if market == "sf":
                record(f"risk_{strategy}_reserve", run["reserve"][strategy] * 100,
                       "percent", (manifest,), f"{strategy} reserve fraction times 100")

    with (ROOT / "final-paper/numbers.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("name", "value", "unit", "source_files", "how_computed"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
