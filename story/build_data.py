"""Build the story's public data snapshot from archived evidence."""

import csv
import json
import re
import subprocess
from collections import defaultdict
from datetime import date, datetime, time
from math import fsum, isclose
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "vpp/results/R"
PYTHON = ROOT / "vpp/results/python"
STAMP = "20261213T090325Z"
PROFILE = "py-profiles-1"
MONTHS = dict(zip(("Apr", "Jun", "Jul", "Aug", "Oct"),
                  ("2026-04", "2026-06", "2026-07", "2026-08", "2026-10")))
MARKETS = ("sf", "nyc")
ACTORS = ("Jhon", "Ian", "Claude Code", "Codex", "ChatGPT", "other")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def one(items, context):
    matches = list(items)
    if len(matches) != 1:
        raise ValueError(f"Expected one match for {context}; found {len(matches)}")
    return matches[0]


def mean(values):
    return fsum(values) / len(values)


def headline(sources):
    result = {}
    monthly_gaps, mean_gaps, signups, designs = [], [], set(), set()
    for market in MARKETS:
        result[market] = {}
        for alpha in ("0", "0.5", "1"):
            values = {"r": {}, "python": {}}
            for label, month in MONTHS.items():
                pattern = f"*_{PROFILE}_a{alpha}_{market}_{month}"
                folders = {
                    "r": one(R.glob(pattern), R / pattern),
                    "python": PYTHON / f"{STAMP}_{market.upper()}_{month}",
                }
                for language, folder in folders.items():
                    path = folder / "value.csv"
                    manifest = folder / "run.json"
                    sources.update((path, manifest))
                    run = json.loads(manifest.read_text(encoding="utf-8"))
                    profile = run["profiles"]
                    if language == "r":
                        designs.add((run["households"], run["b_min_kW"],
                                     run["battery"]["E"], run["battery"]["P"]))
                    if language == "python":
                        profile = profile["generator"]
                    if profile != PROFILE:
                        raise ValueError(f"Unexpected household profiles in {manifest}")
                    row = one((row for row in read_csv(path)
                               if float(row["alpha"]) == float(alpha) and float(row["beta"]) == 0),
                              f"{path} at alpha={alpha}, beta=0")
                    values[language][label] = float(row["value_per_household_year"])
                    signups.add(float(row["signup"]))
                monthly_gaps.append(abs(values["r"][label] - values["python"][label]))
            r_mean, python_mean = (mean(monthly.values()) for monthly in values.values())
            result[market][alpha] = dict(alpha=float(row["alpha"]), beta=float(row["beta"]),
                                         r_mean=r_mean, python_mean=python_mean,
                                         r_monthly=values["r"], python_monthly=values["python"])
            mean_gaps.append(abs(r_mean - python_mean))
    signup = one(signups, "shared signup assumption")
    for market in MARKETS:
        result[market]["0"]["payback_years"] = signup / result[market]["0"]["r_mean"]
    households, min_bid_kw, battery_kwh, battery_kw = one(designs, "shared R design")
    design = dict(households=households, min_bid_kw=min_bid_kw,
                  battery_kwh=battery_kwh, battery_kw=battery_kw)
    return dict(result, signup_usd=signup, design=design, max_monthly_gap=max(monthly_gaps),
                max_mean_gap=max(mean_gaps))


def prices(sources):
    result = {}
    for market, zone, tz in (("sf", "SLAP_PGSF-APND", "America/Los_Angeles"),
                             ("nyc", "N.Y.C.", "America/New_York")):
        hourly = defaultdict(list)
        by_date = defaultdict(list)
        observations = []
        for month in MONTHS.values():
            path = ROOT / "vpp/data/clean" / f"{month}_{zone}.csv"
            sources.add(path)
            rows = read_csv(path)
            if not rows:
                raise ValueError(f"No hourly prices in {path}")
            for row in rows:
                local = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
                local = local.astimezone(ZoneInfo(tz))
                hour = int(row["local_hour"]) if "local_hour" in row else local.hour
                price = float(row["price_usd_per_kwh"])
                hourly[hour].append(price)
                by_date[local.date()].append(price)
                observations.append((price, local))
        peak, when = max(observations, key=lambda observation: observation[0])
        negative_hours = sum(price < 0 for price, _ in observations)
        result[market] = {
            "hourly_mean": [round(mean(hourly[hour]), 5) for hour in range(24)],
            "overall_mean": round(mean([price for price, _ in observations]), 5),
            "negative_hours": negative_hours,
            "max_price": round(peak, 5),
            "max_local_datetime": when.isoformat(),
            "daily": [
                {"date": day.isoformat(), "min": round(min(values), 5),
                 "mean": round(mean(values), 5), "max": round(max(values), 5)}
                for day, values in sorted(by_date.items())
            ],
            "hours_above_20c": sum(price > 0.20 for price, _ in observations),
            "share_negative": round(negative_hours / len(observations), 4),
        }
    return result


def reserve(sources):
    result = {}
    for market, month in (("sf", "2026-04"), ("nyc", "2026-07")):
        folder = R / f"risk_{PROFILE}_{market}_{month}"
        daily, summary, manifest = (folder / name for name in ("daily.csv", "summary.csv", "run.json"))
        sources.update((daily, summary, manifest))
        rows, summaries = read_csv(daily), read_csv(summary)
        result[market] = {}
        fractions = json.loads(manifest.read_text(encoding="utf-8"))["reserve"]
        for strategy in ("R1", "R2"):
            selected = sorted((row["date"], float(row["cost_usd"])) for row in rows
                              if row["strategy"] == strategy and float(row["multiplier"]) == 1)
            expected = one((row for row in summaries if row["strategy"] == strategy
                            and float(row["multiplier"]) == 1), f"{summary} {strategy}")
            worst_date, worst = max(selected, key=lambda point: point[1])
            average = mean([cost for _, cost in selected])
            if (len(selected) != int(expected["days"])
                    or not isclose(average, float(expected["mean_daily_cost_usd"]), abs_tol=1e-9)
                    or not isclose(worst, float(expected["worst_day_cost_usd"]), abs_tol=1e-9)):
                raise ValueError(f"Daily costs disagree with {summary} for {strategy}")
            series = [{"date": day, "cost_usd": round(cost, 2)} for day, cost in selected]
            entry = dict(reserve_fraction=fractions[strategy], daily=series,
                         mean_cost_usd=round(average, 2), worst_cost_usd=round(worst, 2),
                         worst_date=worst_date)
            if market == "nyc":
                for point in series:
                    point["net_revenue_usd"] = -point["cost_usd"]
                entry.update(mean_net_revenue_usd=-entry["mean_cost_usd"],
                             worst_net_revenue_usd=-entry["worst_cost_usd"])
            result[market][strategy] = entry
    return result


def process(sources):
    main, codex, report = (ROOT / "report" / name for name in
                           ("process_log.csv", "process_log_codex.csv", "index.html"))
    sources.update((main, codex, report))
    rows = read_csv(main) + read_csv(codex)
    steps = {date(2026, 12, day).isoformat(): dict.fromkeys(ACTORS, 0) for day in range(1, 15)}
    mistakes, timestamps = [], []
    for row in rows:
        day = row["date"]
        if day in steps:
            groups = {actor for actor in ACTORS[:-1]
                      if re.search(rf"\b{re.escape(actor)}\b", row["actor"], re.IGNORECASE)}
            for actor in groups or {"other"}:
                steps[day][actor] += 1
        if row["ai_mistake_caught"].strip().lower() == "yes":
            step = row["step"].strip()
            if len(step) > 160:
                step = step[:159].rsplit(" ", 1)[0] + "…"
            mistakes.append(dict(id=row["id"], date=day, step=step))
        if day >= "2026-12-11" and row["time"].strip():
            timestamp = datetime.combine(date.fromisoformat(day), time.fromisoformat(row["time"]))
            timestamps.append((timestamp, row))
    decisions = re.findall(r"<td>\s*(D\d+)\s*</td>", report.read_text(encoding="utf-8"))
    first, last = (dict(timestamp=stamp.isoformat(), id=row["id"], time_source=row["time_source"])
                   for stamp, row in (min(timestamps, key=lambda item: item[0]),
                                      max(timestamps, key=lambda item: item[0])))
    return dict(steps_by_day=steps, total_rows=len(rows), mistake_count=len(mistakes),
                mistakes=mistakes, decision_count=len(decisions), last_decision_id=decisions[-1],
                first_part2=first, last_part2=last)


def build(sources):
    r_tests = sorted((ROOT / "vpp/R/tests/testthat").glob("test-*.R"))
    py_tests = sorted((ROOT / "vpp/python").rglob("*.py"))
    r_folders = [path for path in R.glob(f"*_{PROFILE}_*") if path.is_dir()]
    py_folders = [path for path in PYTHON.glob(f"{STAMP}_*") if path.is_dir()]
    for matches, label in ((r_tests, "R test files"), (py_tests, "Python files"),
                           (r_folders, "shared-profile R folders"), (py_folders, "base-stamp Python folders")):
        if not matches:
            raise ValueError(f"No {label} found")
    sources.update((*r_tests, *py_tests, *r_folders, *py_folders, ROOT / ".git/HEAD"))
    return dict(r_result_folders=len(r_folders), python_result_folders=len(py_folders),
                r_test_files=len(r_tests),
                python_test_functions=sum(len(re.findall(r"^\s*def test_", path.read_text(encoding="utf-8"),
                                                         re.MULTILINE)) for path in py_tests),
                commit=subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                               cwd=ROOT, text=True).strip())


def main():
    data, sources = {}, {}
    for section in (headline, prices, reserve, process, build):
        paths = set()
        data[section.__name__] = section(paths)
        sources[section.__name__] = sorted(path.relative_to(ROOT).as_posix() for path in paths)
    data["sources"] = sources
    payload = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if len(payload.encode("utf-8")) > 200_000:
        raise ValueError("Story data exceeds 200 KB")
    (ROOT / "story/data.json").write_text(payload, encoding="utf-8")


if __name__ == "__main__":
    main()
