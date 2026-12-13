"""Price loading (vpp/data/clean) and the synthetic household generator (SPEC §7: labelled synthetic,
documented generator, fixed seed). The generator is ours (Python side); see PROFILES.md."""
from __future__ import annotations

from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]          # vpp/
CLEAN = ROOT / "data" / "clean"

MARKETS = {
    "SF": {"zone": "SLAP_PGSF-APND", "tz": "America/Los_Angeles", "lat": 37.77, "lon": -122.42, "std_utc": -8, "code": 1},
    "NYC": {"zone": "N.Y.C.", "tz": "America/New_York", "lat": 40.71, "lon": -74.01, "std_utc": -5, "code": 2},
}

GENERATOR_VERSION = "py-profiles-1"
DEFAULT_SEED = 20261212
PROFILE_PARAMS = {
    "demand_mean_kwh_day": 18.0, "demand_household_sigma": 0.25, "demand_hourly_noise_sd": 0.15,
    "demand_floor_kwh": 0.05,
    "solar_kw_dc_min": 4.0, "solar_kw_dc_max": 6.0, "solar_derate": 0.80,
    "clearness_min": 0.6, "clearness_max": 1.0, "solar_household_noise_sd": 0.03,
}


def load_prices(market: str, month: str) -> pd.DataFrame:
    """Hourly prices for one local calendar month: columns timestamp (UTC), p ($/kWh)."""
    zone = MARKETS[market]["zone"]
    df = pd.read_csv(CLEAN / f"{month}_{zone}.csv")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.sort_values("timestamp").reset_index(drop=True)
    if df["timestamp"].duplicated().any():
        raise ValueError("duplicate timestamps in price file")
    return pd.DataFrame({"timestamp": df["timestamp"], "p": df["price_usd_per_kwh"].astype(float)})


def _demand_shape(hours: np.ndarray) -> np.ndarray:
    h = hours + 0.5
    return 0.6 + 0.5 * np.exp(-((h - 7.5) ** 2) / 2.0) + 1.0 * np.exp(-((h - 19.0) ** 2) / (2 * 1.5 ** 2))


def _sin_elevation(ts_utc: pd.DatetimeIndex, lat: float, lon: float, std_utc: int) -> np.ndarray:
    """sin(solar elevation) at the middle of each hour; simple declination/hour-angle model
    (no equation of time). Uses local standard time, so daylight saving does not shift the sun."""
    mid = ts_utc + pd.Timedelta(minutes=30)
    std = mid + pd.Timedelta(hours=std_utc)
    n = std.dayofyear.to_numpy()
    solar_hour = std.hour.to_numpy() + std.minute.to_numpy() / 60 + (lon - 15 * std_utc) / 15.0
    decl = np.deg2rad(23.44) * np.sin(2 * np.pi * (284 + n) / 365.0)
    omega = np.deg2rad(15.0 * (solar_hour - 12.0))
    phi = np.deg2rad(lat)
    return np.sin(phi) * np.sin(decl) + np.cos(phi) * np.cos(decl) * np.cos(omega)


def make_profiles(market: str, timestamps: pd.Series, N: int = 100, seed: int = DEFAULT_SEED):
    """Return demand d and solar s, each (N, T) in kWh per hour. Labelled SYNTHETIC."""
    m = MARKETS[market]
    ts = pd.DatetimeIndex(timestamps)
    local = ts.tz_convert(ZoneInfo(m["tz"]))
    first = local[0]
    rng = np.random.default_rng([seed, m["code"], first.year, first.month])
    P = PROFILE_PARAMS
    T = len(ts)
    # demand
    hours = local.hour.to_numpy()
    shape = _demand_shape(hours)
    shape_day = _demand_shape(np.arange(24)).sum()
    daily_mean = P["demand_mean_kwh_day"] * rng.lognormal(0.0, P["demand_household_sigma"], N)
    noise = 1 + rng.normal(0, P["demand_hourly_noise_sd"], (N, T))
    d = np.maximum(P["demand_floor_kwh"], np.outer(daily_mean / shape_day, shape) * noise)
    # solar: day-level clearness shared by all households (weather is common), small household noise
    size = rng.uniform(P["solar_kw_dc_min"], P["solar_kw_dc_max"], N)
    days = pd.Index(local.date)
    uniq = days.unique()
    k_day = dict(zip(uniq, rng.uniform(P["clearness_min"], P["clearness_max"], len(uniq))))
    k = np.array([k_day[x] for x in days])
    clear = np.maximum(0.0, _sin_elevation(ts, m["lat"], m["lon"], m["std_utc"]))
    hh_noise = np.maximum(0.0, 1 + rng.normal(0, P["solar_household_noise_sd"], (N, T)))
    s = np.outer(size * P["solar_derate"], clear * k) * hh_noise
    return d, s, {"generator": GENERATOR_VERSION, "seed": seed, "N": N, "params": P,
                  "solar_kw_dc": size.round(4).tolist()}
