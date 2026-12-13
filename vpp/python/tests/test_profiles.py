"""Synthetic profile generator: deterministic, non-negative, solar zero at night (SPEC §7)."""
import numpy as np
import pandas as pd

from vpp_py.data import make_profiles, _sin_elevation, MARKETS


def ts(start="2026-07-01T07:00:00Z", T=72):
    return pd.Series(pd.date_range(start, periods=T, freq="h"))


def test_deterministic_and_nonnegative():
    d1, s1, _ = make_profiles("SF", ts(), N=5, seed=1)
    d2, s2, _ = make_profiles("SF", ts(), N=5, seed=1)
    assert np.array_equal(d1, d2) and np.array_equal(s1, s2)
    assert (d1 > 0).all() and (s1 >= 0).all()
    d3, _, _ = make_profiles("SF", ts(), N=5, seed=2)
    assert not np.array_equal(d1, d3)


def test_solar_zero_when_sun_below_horizon():
    t = ts(T=24 * 7)
    _, s, _ = make_profiles("SF", t, N=3, seed=1)
    m = MARKETS["SF"]
    below = _sin_elevation(pd.DatetimeIndex(t), m["lat"], m["lon"], m["std_utc"]) <= 0
    assert below.any() and (s[:, below] == 0).all()


def test_solar_peaks_around_local_noon():
    t = ts(T=24 * 7)
    _, s, _ = make_profiles("SF", t, N=3, seed=1)
    local_hour = pd.DatetimeIndex(t).tz_convert("America/Los_Angeles").hour
    by_hour = pd.Series(s.mean(axis=0)).groupby(np.asarray(local_hour)).mean()
    assert 11 <= int(by_hour.idxmax()) <= 14   # PDT: solar noon in SF is about 1:10 PM
