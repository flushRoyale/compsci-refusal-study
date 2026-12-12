# San Francisco and NYC hourly prices — months for comparison

Screening zone: **N.Y.C.** (NYISO zone J). June–August 2026 are recent summer options. April and October 2026 are shoulder-season options screened for calmer prices. All values come from the cleaned hourly P-2A series for the full local calendar month. [Raw ZIP URLs and SHA-256 checksums](raw/SOURCES.md)

| Month | Screening group | Observed hours | Max ($/MWh) | Mean ($/MWh) | 99th percentile ($/MWh) | Hours > $200/MWh | Negative-price hours |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [2026-04](clean/2026-04_N.Y.C..csv) | Calm candidate | 720 | 133.09 | 41.67 | 107.17 | 0 | 0 |
| [2026-06](clean/2026-06_N.Y.C..csv) | Summer candidate | 720 | 165.65 | 51.62 | 132.83 | 0 | 0 |
| [2026-07](clean/2026-07_N.Y.C..csv) | Summer candidate | 744 | 847.79 | 77.45 | 610.44 | 40 | 0 |
| [2026-08](clean/2026-08_N.Y.C..csv) | Summer candidate | 744 | 151.00 | 52.17 | 119.54 | 0 | 0 |
| [2026-10](clean/2026-10_N.Y.C..csv) | Calm candidate | 744 | 94.24 | 44.68 | 86.97 | 0 | 0 |

Means weight hours equally. The 99th percentile uses pandas' linear quantile convention applied to observed prices. The counts use strict comparisons against $200/MWh and zero. Displayed price statistics are rounded to two decimals. All five candidate downloads succeeded.

July is the only screened month with prices above $200/MWh. April has the lowest mean, and October has the lowest maximum and 99th percentile. NYC is the comparison market. The study months remain open. The five screened months contain zero negative-price hours, so any historical test of negative-price behavior can use the San Francisco observations below.

To reproduce the summary from the cleaned files:

```python
from pathlib import Path

import pandas as pd

for month in ("2026-04", "2026-06", "2026-07", "2026-08", "2026-10"):
    path = Path("vpp/data/clean") / f"{month}_N.Y.C..csv"
    price = pd.read_csv(path)["price_usd_per_mwh"]
    print(month, len(price), f"{price.max():.2f}", f"{price.mean():.2f}",
          f"{price.quantile(0.99):.2f}", (price > 200).sum(), (price < 0).sum())
```

## San Francisco primary study area

CAISO's PG&E San Francisco sub-load aggregation point (`SLAP_PGSF-APND`) has
complete hourly day-ahead LMP coverage for all five local calendar months
also covered by NYC. Prices are in $/MWh, with the same summary conventions
as the NYC table. [Data guide](README.md) · [Raw archive provenance](raw/SOURCES.md)

| Month | Observed hours | Max ($/MWh) | Mean ($/MWh) | 99th percentile ($/MWh) | Hours > $200/MWh | Negative-price hours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [2026-04](clean/2026-04_SLAP_PGSF-APND.csv) | 720 | 59.22 | 20.37 | 48.22 | 0 | 88 |
| [2026-06](clean/2026-06_SLAP_PGSF-APND.csv) | 720 | 62.44 | 24.88 | 49.26 | 0 | 38 |
| [2026-07](clean/2026-07_SLAP_PGSF-APND.csv) | 744 | 100.32 | 40.62 | 76.58 | 0 | 0 |
| [2026-08](clean/2026-08_SLAP_PGSF-APND.csv) | 744 | 126.97 | 52.32 | 108.90 | 0 | 0 |
| [2026-10](clean/2026-10_SLAP_PGSF-APND.csv) | 744 | 260.81 | 55.19 | 148.78 | 3 | 0 |

October is the only screened San Francisco month with prices above $200/MWh.
July is the only screened NYC month to cross that threshold. An October-only
comparison includes the San Francisco spike hours. A July-only comparison
includes the NYC spike hours. April and June cover observed negative prices
for the San Francisco model. Jhon and Ian still need to settle the study
periods and the export-price rule for negative-price hours.

To reproduce the San Francisco table, run the summary snippet above with
the filename pattern `{month}_SLAP_PGSF-APND.csv`.
