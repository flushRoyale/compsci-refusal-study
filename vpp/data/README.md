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
