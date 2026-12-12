# NYISO day-ahead hourly zonal prices

The [NYISO MIS P-2A archive index](https://mis.nyiso.com/public/P-2Alist.htm) lists monthly CSV downloads under **Archived Files (zip format)**. NYISO says these archives incorporate historical corrections.

```text
https://mis.nyiso.com/public/csv/damlbmp/YYYYMM01damlbmp_zone_csv.zip
```

The ZIP contains daily `YYYYMMDDdamlbmp_zone.csv` members spanning all reported zones. The observed header is:

```text
Time Stamp,Name,PTID,LBMP ($/MWHr),Marginal Cost Losses ($/MWHr),Marginal Cost Congestion ($/MWHr)
```

`Name` contains the exact zone spelling. The CSV timestamps are local Eastern interval starts. The November 2026 [paired HTML archive](https://mis.nyiso.com/public/htm/damlbmp/20261101damlbmp_zone_htm.zip) labels the repeated 01:00 hour EDT first, EST second. The cleaner preserves that order while converting to UTC and checks complete hourly coverage of the requested Eastern calendar month, including clock changes. It rejects missing or nonnumeric prices and preserves negative prices. The output fields are `timestamp` (ISO 8601 UTC), `zone`, `price_usd_per_mwh`, and `price_usd_per_kwh` (LBMP divided by 1,000).

Run from the repository root with Python and pandas 2.0 or newer. These examples use one candidate month.

```sh
/opt/anaconda3/bin/python3 vpp/data/get_nyiso.py download --zone N.Y.C. 2026-07
/opt/anaconda3/bin/python3 vpp/data/get_nyiso.py clean --zone N.Y.C. 2026-07
/opt/anaconda3/bin/python3 -m pytest -q vpp/data/tests
```

The download command accepts the zone for consistency with the clean command. The source ZIP includes all zones. Existing raw ZIPs are reused byte for byte. The download ledger records the URL, UTC date, SHA-256, or an error for a failed attempt. The clean command works offline and writes a separate CSV per zone and month.

## San Francisco and NYC comparison

San Francisco uses CAISO's PG&E San Francisco sub-load aggregation point
`SLAP_PGSF-APND`. The CAISO OASIS `PRC_LMP` v12 query uses market `DAM`
and CSV ZIP format (`resultformat=6`). Within the CSV, the cleaner selects
`XML_DATA_ITEM=LMP_PRC` and reads the total price in $/MWh from the field
named `MW`. `INTERVALSTARTTIME_GMT` supplies the UTC timestamp. Each month
is bounded by midnight Pacific time for San Francisco and midnight Eastern
time for NYC. Compare local calendar months or join the files on their UTC
timestamps when an analysis needs simultaneous prices.

[CAISO sub-LAP reference](https://bpmcm.caiso.com/Lists/PRR%20Details/Attachments/1390/BPM_for_Direct_Telemetry_V19%20Redline.pdf#page=123) · [CAISO API guide](https://www.caiso.com/Documents/OASIS-Frequently-Asked-Questions.pdf#page=4) · [CAISO price reports](https://www.caiso.com/todays-outlook/prices)

```sh
/opt/anaconda3/bin/python3 vpp/data/get_caiso.py download 2026-04 2026-06 2026-07 2026-08 2026-10
/opt/anaconda3/bin/python3 vpp/data/get_caiso.py clean 2026-04 2026-06 2026-07 2026-08 2026-10
```

The commands select the same five local months as the NYC screen.
CAISO may return HTTP 429 for successive requests. Wait and retry
missing months individually. Already verified raw archives are reused.
Both datasets are hourly wholesale prices in the same cleaned schema.
