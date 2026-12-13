# Synthetic household profiles (Python generator `py-profiles-1`)

SPEC §7 asks for **synthetic** demand and solar from a documented generator with a fixed random seed. The spec does not fix the profile shapes or the solar system size, so the values below are **our assumptions**. They are labelled as such, and none is sourced data. Code: `vpp_py/data.py::make_profiles`. Seed 20261212. One random stream per market and month: `numpy.random.default_rng([seed, market_code, year, month])`.

| Part | Rule | Values |
|---|---|---|
| Daily demand per household | 18 kWh/day × lognormal(0, 0.25) | household-level spread |
| Hourly demand shape (local clock hour h) | 0.6 + 0.5·exp(−(h+0.5−7.5)²/2) + 1.0·exp(−(h+0.5−19)²/4.5), scaled to the daily total | morning and evening peaks |
| Demand noise | × (1 + N(0, 0.15)) per hour, floor 0.05 kWh | |
| Solar system size | Uniform(4, 6) kW DC per household | |
| Solar output | size × 0.80 derate × max(0, sin(solar elevation)) × daily clearness | clear-sky shape from latitude and day of year (declination and hour-angle model, local standard time, no equation of time) |
| Daily clearness | Uniform(0.6, 1.0), the **same for every household** on a given day (shared weather) | |
| Household solar noise | × max(0, 1 + N(0, 0.03)) | |
| Sites | SF 37.77° N, 122.42° W; NYC 40.71° N, 74.01° W | |

**Resulting averages for SF in July 2026:** demand 18.5 kWh/day per household, solar 26.4 kWh/day. The solar figure is on the high side for foggy San Francisco summers. It is a stylized input, not a measurement.

**Shared files for T7:** `vpp/data/synthetic/py-profiles-1/<market>_<month>.csv.gz` (timestamp UTC, household, demand_kwh, solar_kwh; 100 households) plus a `.json` with the parameters. Written by `export_profiles.py`. T7 only means something if the R side reads these same files (or the Python side reads R's). Which profiles to share is a decision for Ian and Jhon.
