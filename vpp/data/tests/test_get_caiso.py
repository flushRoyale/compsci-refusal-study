import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from get_caiso import clean_archive


def make_archive(path, prices):
    header = "INTERVALSTARTTIME_GMT,NODE,MARKET_RUN_ID,XML_DATA_ITEM,MW\n"
    with ZipFile(path, "w") as archive:
        archive.writestr("sample.csv", header + "\n".join(prices))
    return path


def test_uses_total_dam_lmp_and_preserves_negative_prices(tmp_path):
    rows = [
        "2026-07-01T08:00:00Z,SLAP_PGSF-APND,DAM,LMP_PRC,250",
        "2026-07-01T07:00:00Z,SLAP_PGSF-APND,DAM,LMP_PRC,-25",
        "2026-07-01T07:00:00Z,SLAP_PGSF-APND,DAM,LMP_ENE_PRC,15",
        "2026-07-01T07:00:00Z,SLAP_PGSF-APND,RTM,LMP_PRC,65",
    ]
    result = clean_archive(make_archive(tmp_path / "sample.zip", rows))
    assert result.timestamp.tolist() == ["2026-07-01T07:00:00Z", "2026-07-01T08:00:00Z"]
    assert result.price_usd_per_kwh.tolist() == [-0.025, 0.25]


@pytest.mark.parametrize("prices,message", [(["25", "25"], "duplicate"), ([""], "price")])
def test_rejects_duplicate_hours_and_missing_prices(tmp_path, prices, message):
    rows = [f"2026-07-01T07:00:00Z,SLAP_PGSF-APND,DAM,LMP_PRC,{p}" for p in prices]
    with pytest.raises(ValueError, match=message):
        clean_archive(make_archive(tmp_path / "sample.zip", rows))
