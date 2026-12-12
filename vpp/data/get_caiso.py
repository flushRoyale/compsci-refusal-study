"""Download CAISO San Francisco day-ahead prices and clean them offline."""

import argparse
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from math import isfinite
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

import pandas as pd

from get_nyiso import DATA, month_start, record_source

ZONE = "SLAP_PGSF-APND"
PACIFIC = "America/Los_Angeles"
BASE_URL = "https://oasis.caiso.com/oasisapi/SingleZip"


def month_bounds(month):
    start = pd.Timestamp(month_start(month), tz=PACIFIC)
    end = start + pd.offsets.MonthBegin()
    return start.tz_convert("UTC"), end.tz_convert("UTC")


def query_url(month):
    start, end = month_bounds(month)
    return BASE_URL + "?" + urlencode({
        "resultformat": 6, "queryname": "PRC_LMP", "version": 12,
        "startdatetime": start.strftime("%Y%m%dT%H:%M-0000"),
        "enddatetime": end.strftime("%Y%m%dT%H:%M-0000"),
        "market_run_id": "DAM", "node": ZONE,
    })


def clean_archive(path):
    with ZipFile(path) as archive:
        members = [name for name in archive.namelist() if name.endswith(".csv")]
        if len(members) != 1:
            raise ValueError(f"expected one CAISO pricing CSV, received {archive.namelist()}")
        with archive.open(members[0]) as source:
            rows = pd.read_csv(source)
    rows = rows.loc[
        rows["NODE"].eq(ZONE) & rows["MARKET_RUN_ID"].eq("DAM")
        & rows["XML_DATA_ITEM"].eq("LMP_PRC")
    ].copy()
    if rows.empty:
        raise ValueError("missing San Francisco day-ahead total LMP rows")
    starts = pd.to_datetime(rows["INTERVALSTARTTIME_GMT"], utc=True, errors="raise")
    if starts.isna().any() or starts.duplicated().any():
        raise ValueError("missing or duplicate CAISO interval start")
    prices = pd.to_numeric(rows["MW"], errors="coerce")
    if not prices.map(isfinite).all():
        raise ValueError("missing or invalid LMP price")
    return pd.DataFrame({
        "timestamp": starts.dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "zone": ZONE,
        "price_usd_per_mwh": prices,
        "price_usd_per_kwh": prices / 1000,
    }).sort_values("timestamp", ignore_index=True)


def clean_month(path, month):
    rows = clean_archive(path)
    start, end = month_bounds(month)
    expected = pd.date_range(start, end, freq="h", inclusive="left")
    actual = pd.DatetimeIndex(pd.to_datetime(rows["timestamp"], utc=True))
    if not actual.equals(expected):
        raise ValueError(f"incomplete or off-grid CAISO intervals ({len(actual)}/{len(expected)} rows)")
    return rows


def download(path, month):
    if path.exists():
        return
    url = query_url(month)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urlopen(url, timeout=30) as response:
            payload = response.read()
        # Verify the pricing report and coverage before publishing an immutable archive.
        clean_month(BytesIO(payload), month)
        with NamedTemporaryFile(dir=path.parent) as temporary:
            temporary.write(payload)
            temporary.flush()
            try:
                path.hardlink_to(temporary.name)
            except FileExistsError:
                return
    except (OSError, HTTPException, BadZipFile, ValueError, KeyError) as error:
        record_source(path.parent, url, "failed", detail=str(error))
        raise
    record_source(path.parent, url, "downloaded", sha256(payload).hexdigest(), path.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["download", "clean"])
    parser.add_argument("months", nargs="+", metavar="YYYY-MM")
    args = parser.parse_args()
    failed = False
    for month in args.months:
        try:
            month_start(month)
            raw = DATA / "raw" / f"caiso_{month}_{ZONE}.zip"
            if args.step == "download":
                download(raw, month)
                output = raw
            else:
                rows = clean_month(raw, month)
                output = DATA / "clean" / f"{month}_{ZONE}.csv"
                output.parent.mkdir(parents=True, exist_ok=True)
                rows.to_csv(output, index=False)
            print(output, flush=True)
        except (OSError, HTTPException, BadZipFile, ValueError, KeyError) as error:
            failed = True
            print(f"{month}: {error}", file=sys.stderr, flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
