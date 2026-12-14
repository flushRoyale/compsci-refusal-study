"""Calculate Program A from the archived Python value runs."""
import calendar
import csv
import json
import math
from pathlib import Path
from statistics import mean, pstdev

OUTPUT = Path(__file__).resolve().parent
RESULTS = Path("vpp/results/python")
MARKETS = ("sf", "nyc")
MONTHS = ("2026-04", "2026-06", "2026-07", "2026-08", "2026-10")
ALPHAS = (0, 0.5, 1)
RATES = (0, 0.03, 0.07)
UPFRONTS = (0, 250, 500, 750, 1000, 1500, 2000, 3000)
BASE_UPFRONT = 500
YEARS = 10
ZERO_TOL = 1e-9

FIELDS = (
    "market", "alpha", "discount_rate", "upfront_usd", "annual_value_usd",
    "break_even_upfront_usd", "household_share", "aggregator_margin_usd",
    "payback_years", "discounted_payback_years",
)


def read_run(market, month, stamp, suffix, capacity, power):
    run_id = f"{stamp}_{market.upper()}_{month}{suffix}"
    folder = RESULTS / run_id
    metadata_path = folder / "run.json"
    value_path = folder / "value.csv"
    metadata = json.loads(metadata_path.read_text())
    year, month_number = map(int, month.split("-"))
    hours = calendar.monthrange(year, month_number)[1] * 24
    expected = {
        "run_id": run_id,
        "label": f"{market.upper()} {month}{suffix}",
        "market": market.upper(),
        "implementation": "python",
        "spec_version": "1.0.1",
        "hours": hours,
        "lambda": 0,
        "signup": BASE_UPFRONT,
    }
    for key, value in expected.items():
        if metadata[key] != value:
            raise ValueError(f"{metadata_path}: unexpected {key}: {metadata[key]!r}")
    if not metadata["first_hour_utc"].startswith(f"{month}-01T"):
        raise ValueError(f"{metadata_path}: first hour is outside the expected month")
    battery = {"E": capacity, "P": power, "eta_c": 0.95, "eta_d": 0.95,
               "r": 0.20, "e0_used": capacity / 2}
    if any(metadata["battery"][key] != value for key, value in battery.items()):
        raise ValueError(f"{metadata_path}: unexpected battery")

    values = {}
    with value_path.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if float(row["beta"]) != 0:
                continue
            alpha = float(row["alpha"])
            value = float(row["value_per_household_year"])
            if alpha in values or alpha not in ALPHAS or not math.isfinite(value):
                raise ValueError(f"{value_path}: invalid or duplicate alpha/value")
            if (int(row["hours"]), int(row["N"]), float(row["signup"])) != (
                hours, metadata["N"], BASE_UPFRONT
            ):
                raise ValueError(f"{value_path}: row disagrees with run metadata")
            if alpha == 1 and abs(value) > ZERO_TOL:
                raise ValueError(f"{value_path}: full-credit value exceeds zero tolerance")
            if alpha != 1 and value <= 0:
                raise ValueError(f"{value_path}: expected positive value at alpha {alpha}")
            values[alpha] = value
    if values.keys() != set(ALPHAS):
        raise ValueError(f"{value_path}: missing beta-zero rows")
    return values, {"value_csv": str(value_path), "run_json": str(metadata_path)}


def payment_metrics(annual, rate, upfront):
    receipts = [annual / (1 + rate)**year for year in range(1, YEARS + 1)]
    cumulative = [math.fsum(receipts[:year]) for year in range(1, YEARS + 1)]
    break_even = cumulative[-1] if rate else YEARS * annual
    discounted_payback = "never"
    if annual:
        discounted_payback = next(
            (year for year, value in enumerate(cumulative, 1) if value >= upfront),
            "not within 10 years",
        )
    return {
        "break_even_upfront_usd": break_even,
        "household_share": upfront / break_even if annual else None,
        "aggregator_margin_usd": break_even - upfront,
        "payback_years": upfront / annual if annual else "never",
        "discounted_payback_years": discounted_payback,
    }


def summarize(monthly, alpha):
    # Keep the archived monthly inputs visible, but exclude solver noise from economics.
    values = [0.0] * len(monthly) if alpha == 1 else list(monthly.values())
    annual = mean(values)
    low, high, sd = min(values), max(values), pstdev(values)
    base = {str(rate): payment_metrics(annual, rate, BASE_UPFRONT) for rate in RATES}
    return {
        "annual_value_usd": annual,
        "monthly_value_usd": monthly,
        "break_even_upfront_usd": {
            rate: result["break_even_upfront_usd"] for rate, result in base.items()
        },
        "base_upfront": base,
        "risk": {
            "min_usd": low,
            "max_usd": high,
            "mean_usd": annual,
            "population_sd_usd": sd,
            "coefficient_of_variation": sd / annual if annual else None,
            "worst_month_world_usd": YEARS * low,
            "worst_month_covers_base_upfront": YEARS * low >= BASE_UPFRONT,
            "best_month_world_usd": YEARS * high,
        },
    }


def battery_case(stamp, suffix, capacity, power):
    result, sources = {}, {}
    for market in MARKETS:
        monthly_runs, sources[market] = {}, {}
        for month in MONTHS:
            monthly_runs[month], sources[market][month] = read_run(
                market, month, stamp, suffix, capacity, power
            )
        result[market] = {
            str(alpha): summarize({month: values[alpha] for month, values in monthly_runs.items()}, alpha)
            for alpha in ALPHAS
        }
    return result, sources


def main():
    summary, base_sources = battery_case("20261213T090325Z", "", 10, 5)
    powerwall3, pw3_sources = battery_case("20261213T095505Z", "_pw3", 13.5, 11.5)
    summary["powerwall3"] = {
        "label": "Python only, no R counterpart; single power limit 11.5 kW overstates charging (datasheet: 5 kW)",
        **powerwall3,
    }
    summary["sources"] = {"base": base_sources, "powerwall3": pw3_sources}
    with (OUTPUT / "program_a_py.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for market in MARKETS:
            for alpha in ALPHAS:
                annual = summary[market][str(alpha)]["annual_value_usd"]
                for rate in RATES:
                    for upfront in UPFRONTS:
                        writer.writerow({
                            "market": market, "alpha": alpha, "discount_rate": rate,
                            "upfront_usd": upfront, "annual_value_usd": annual,
                            **payment_metrics(annual, rate, upfront),
                        })
    (OUTPUT / "program_a_py_summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
