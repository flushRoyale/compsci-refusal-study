"""Download immutable NYISO P-2A archives and clean one zone's hourly prices."""

import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from math import isfinite
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

import pandas as pd

DATA = Path(__file__).resolve().parent
BASE_URL = "https://mis.nyiso.com/public/csv/damlbmp"
PRICE = "LBMP ($/MWHr)"
EASTERN = "America/New_York"


def month_start(month):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError("month must be YYYY-MM")
    return date.fromisoformat(f"{month}-01")


def archive_name(month):
    return month_start(month).strftime("%Y%m01damlbmp_zone_csv.zip")


def record_source(raw_dir, url, status, digest="", detail=""):
    with (raw_dir / "SOURCES.md").open("a+", encoding="utf-8") as manifest:
        if manifest.tell() == 0:
            manifest.write("# NYISO raw archive provenance\n\n"
                           "| URL | UTC date | Status | SHA-256 | Detail |\n"
                           "| --- | --- | --- | --- | --- |\n")
        day = datetime.now(timezone.utc).date()
        detail = " ".join(detail.split()).replace("|", "&#124;")
        manifest.write(f"| {url} | {day} | {status} | {digest} | {detail} |\n")


def download_month(month, raw_dir):
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / archive_name(month)
    url = f"{BASE_URL}/{path.name}"
    if path.exists():
        return path
    try:
        with urlopen(url, timeout=30) as response:
            payload = response.read()
        with ZipFile(BytesIO(payload)) as bundle:
            corrupt = bundle.testzip()
            if corrupt:
                raise ValueError(f"corrupt ZIP member: {corrupt}")
        with NamedTemporaryFile(dir=raw_dir) as temporary:
            temporary.write(payload)
            temporary.flush()
            # A hard link publishes the complete file and cannot overwrite it.
            try:
                path.hardlink_to(temporary.name)
            except FileExistsError:
                return path
    except (OSError, HTTPException, BadZipFile, ValueError) as error:
        record_source(raw_dir, url, "failed", detail=str(error))
        raise
    record_source(raw_dir, url, "downloaded", sha256(payload).hexdigest())
    return path


def clean_archive(path, zone, month):
    """Return observed hourly prices for one zone, with UTC interval starts."""
    prefix = month_start(month).strftime("%Y%m")
    with ZipFile(path) as bundle:
        members = sorted(name for name in bundle.namelist()
                         if re.fullmatch(rf"{prefix}[0-9]{{2}}damlbmp_zone\.csv", name))
        if not members or len(members) != len(set(members)):
            raise ValueError("missing or duplicate daily zonal CSV members")
        days = []
        for name in members:
            with bundle.open(name) as source:
                daily = pd.read_csv(source, usecols=["Time Stamp", "Name", PRICE])
            selected = daily.loc[daily["Name"].eq(zone)].copy()
            if selected.empty:
                raise ValueError(f"zone {zone!r} absent from {name}")
            wall_time = pd.to_datetime(selected["Time Stamp"], format="mixed", errors="raise")
            day = pd.to_datetime(name[:8], format="%Y%m%d")
            if (wall_time.isna().any() or wall_time.dt.tz is not None
                    or not wall_time.dt.normalize().eq(day).all()
                    or not wall_time.dt.floor("h").eq(wall_time).all()):
                raise ValueError(f"invalid local hourly timestamp in {name}")
            selected["wall_time"] = wall_time
            days.append(selected)

    prices = pd.concat(days, ignore_index=True)
    # Preserve archive order within the repeated fall-back hour. P-2A lists EDT first.
    prices = prices.sort_values("wall_time", kind="stable")
    try:
        utc = prices["wall_time"].dt.tz_localize(
            EASTERN, ambiguous="infer", nonexistent="raise"
        ).dt.tz_convert("UTC")
    except Exception as error:
        raise ValueError(f"cannot resolve NYISO local timestamps: {error}") from error
    if utc.duplicated().any():
        raise ValueError("duplicate hourly timestamp")
    lbmp = pd.to_numeric(prices[PRICE], errors="coerce")
    if not lbmp.map(isfinite).all():
        raise ValueError("missing or invalid LBMP price")
    return pd.DataFrame({
        "timestamp": utc.dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "zone": prices["Name"],
        "price_usd_per_mwh": lbmp,
        "price_usd_per_kwh": lbmp / 1000,
    }).reset_index(drop=True)


def write_clean_month(month, zone):
    path = DATA / "raw" / archive_name(month)
    prices = clean_archive(path, zone, month)
    start = pd.Timestamp(month_start(month), tz=EASTERN)
    end = start + pd.offsets.MonthBegin()
    expected = pd.date_range(start, end, freq="h", inclusive="left").tz_convert("UTC")
    actual = pd.DatetimeIndex(pd.to_datetime(prices["timestamp"], utc=True))
    if not actual.equals(expected):
        raise ValueError(f"incomplete hourly coverage ({len(actual)}/{len(expected)} rows)")
    directory = DATA / "clean"
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / f"{month}_{zone}.csv"
    prices.to_csv(output, index=False)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["download", "clean"])
    parser.add_argument("--zone", required=True, help="exact NYISO Name, e.g. N.Y.C.")
    parser.add_argument("months", nargs="+", metavar="YYYY-MM")
    args = parser.parse_intermixed_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9. _-]*", args.zone):
        parser.error("zone must be an NYISO Name")
    failed = False
    for month in args.months:
        try:
            if args.step == "download":
                output = download_month(month, DATA / "raw")
            else:
                output = write_clean_month(month, args.zone)
            print(output)
        except (OSError, HTTPException, BadZipFile, ValueError) as error:
            failed = True
            print(f"{month}: {error}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
