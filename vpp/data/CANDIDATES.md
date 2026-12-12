# NYISO candidate periods — candidates, not chosen

Screening zone: **N.Y.C.** (NYISO zone J). June–August 2026 are recent summer options. April and October 2026 are shoulder-season options screened for calmer prices. All values come from the cleaned hourly P-2A series for the full local calendar month. [Raw ZIP URLs and SHA-256 checksums](raw/SOURCES.md)

| Month | Screening group | Observed hours | Max ($/MWh) | Mean ($/MWh) | 99th percentile ($/MWh) | Hours > $200/MWh | Negative-price hours |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [2026-04](clean/2026-04_N.Y.C..csv) | Calm candidate | 720 | 133.09 | 41.67 | 107.17 | 0 | 0 |
| [2026-06](clean/2026-06_N.Y.C..csv) | Summer candidate | 720 | 165.65 | 51.62 | 132.83 | 0 | 0 |
| [2026-07](clean/2026-07_N.Y.C..csv) | Summer candidate | 744 | 847.79 | 77.45 | 610.44 | 40 | 0 |
| [2026-08](clean/2026-08_N.Y.C..csv) | Summer candidate | 744 | 151.00 | 52.17 | 119.54 | 0 | 0 |
| [2026-10](clean/2026-10_N.Y.C..csv) | Calm candidate | 744 | 94.24 | 44.68 | 86.97 | 0 | 0 |

Means weight hours equally. The 99th percentile uses pandas' linear quantile convention applied to observed prices. The counts use strict comparisons against $200/MWh and zero. Displayed price statistics are rounded to two decimals. All five candidate downloads succeeded.

July is the only screened month with prices above $200/MWh. April has the lowest mean, and October has the lowest maximum and 99th percentile. Jhon and Ian still need to choose a zone and study periods. The five screened months contain zero negative-price hours, so any historical test of negative-price behavior would need a different period or zone.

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
