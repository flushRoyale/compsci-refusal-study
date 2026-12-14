"""Calculate Program A payment schedules from the archived R value results."""

import csv
import json
from itertools import accumulate, product
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, pstdev

OUTPUT = Path(__file__).resolve().parent
ROOT = OUTPUT.parents[2]
RESULTS = ROOT / "vpp/results/R"
PROFILE = "py-profiles-1"
MONTHS = ("2026-04", "2026-06", "2026-07", "2026-08", "2026-10")
MARKETS = ("sf", "nyc")
ALPHAS = ("0", "0.5", "1")
RATES = ("0", "0.03", "0.07")
UPFRONTS = (0, 250, 500, 750, 1000, 1500, 2000, 3000)
BASE_UPFRONT = 500
YEARS = 10
ZERO_TOLERANCE = 1e-9


def read_month(market, alpha, month, sources):
    pattern = f"*_{PROFILE}_a{alpha}_{market}_{month}"
    matches = list(RESULTS.glob(pattern))
    if len(matches) != 1:
        raise ValueError(f"Expected one R run for {pattern}, found {len(matches)}")
    folder = matches[0]
    manifest, values = folder / "run.json", folder / "value.csv"
    run = json.loads(manifest.read_text(encoding="utf-8"))
    expected = {
        "run_id": folder.name, "profiles": PROFILE, "market": market,
        "month": month, "alpha": float(alpha), "beta": 0, "signup": BASE_UPFRONT,
    }
    for key, value in expected.items():
        if run[key] != value:
            raise ValueError(f"{manifest}: expected {key}={value!r}, found {run[key]!r}")
    with values.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 1:
        raise ValueError(f"{values}: expected one value row, found {len(rows)}")
    row = rows[0]
    for key in ("alpha", "beta", "signup"):
        if float(row[key]) != expected[key]:
            raise ValueError(f"{values}: {key} disagrees with the manifest")
    value = float(row["value_per_household_year"])
    if not isfinite(value):
        raise ValueError(f"{values}: annualized value is nonfinite")
    if alpha == "1" and not isclose(value, 0, abs_tol=ZERO_TOLERANCE):
        raise ValueError(f"{values}: expected only a floating-point residual at alpha=1")
    sources.extend(path.relative_to(ROOT).as_posix() for path in (manifest, values))
    return value


def payment_outcome(annual_value, cumulative, upfront):
    present_value = cumulative[-1]
    if annual_value == 0:
        share, payback, discounted_payback = None, "never", "never"
    else:
        share = upfront / present_value
        payback = upfront / annual_value
        discounted_payback = next(
            (year for year, value in enumerate(cumulative) if value >= upfront),
            "not within 10 years",
        )
    return {
        "break_even_upfront_usd": present_value,
        "household_share": share,
        "aggregator_margin_usd": present_value - upfront,
        "payback_years": payback,
        "discounted_payback_years": discounted_payback,
    }


def analyze(market, alpha, sources, rows):
    raw_monthly = {month: read_month(market, alpha, month, sources) for month in MONTHS}
    monthly = dict.fromkeys(MONTHS, 0.0) if alpha == "1" else raw_monthly
    annual_value = mean(monthly.values())
    minimum, maximum = min(monthly.values()), max(monthly.values())
    sd = pstdev(monthly.values())
    worst_world = YEARS * minimum
    entry = {
        "annual_value_usd": annual_value,
        "monthly_value_usd": monthly,
        "break_even_upfront_usd": {},
        "base_upfront": {},
        "risk": {
            "min_usd": minimum,
            "max_usd": maximum,
            "mean_usd": annual_value,
            "population_sd_usd": sd,
            "coefficient_of_variation": sd / annual_value if annual_value else None,
            "worst_month_world_usd": worst_world,
            "worst_month_covers_base_upfront": worst_world >= BASE_UPFRONT,
            "best_month_world_usd": YEARS * maximum,
        },
    }
    if alpha == "1":
        entry["raw_monthly_value_usd"] = raw_monthly
    for rate in RATES:
        if rate == "0":
            cumulative = [year * annual_value for year in range(YEARS + 1)]
        else:
            discounted = (annual_value / (1 + float(rate)) ** year for year in range(1, YEARS + 1))
            cumulative = list(accumulate(discounted, initial=0.0))
        entry["break_even_upfront_usd"][rate] = cumulative[-1]
        for upfront in UPFRONTS:
            outcome = payment_outcome(annual_value, cumulative, upfront)
            if upfront == BASE_UPFRONT:
                entry["base_upfront"][rate] = outcome
            rows.append({
                "market": market, "alpha": alpha, "discount_rate": rate, "upfront_usd": upfront,
                "annual_value_usd": annual_value, **outcome,
            })
    return entry


def main():
    sources, rows = [], []
    results = {market: {} for market in MARKETS}
    for market, alpha in product(MARKETS, ALPHAS):
        results[market][alpha] = analyze(market, alpha, sources, rows)

    summary = {
        "assumptions": {
            "horizon_years": YEARS, "base_upfront_usd": BASE_UPFRONT,
            "discount_rates": [float(rate) for rate in RATES],
            "beta": 0, "alpha_one_zero_tolerance_usd": ZERO_TOLERANCE,
        },
        "results": results,
        "sources": sorted(sources),
    }
    payload = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    with (OUTPUT / "program_a.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (OUTPUT / "program_a_summary.json").write_text(payload, encoding="utf-8")


if __name__ == "__main__":
    main()
