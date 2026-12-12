import importlib.util
from pathlib import Path
from zipfile import ZipFile

import pytest

spec = importlib.util.spec_from_file_location(
    'get_nyiso', Path(__file__).resolve().parents[1] / 'get_nyiso.py'
)
nyiso = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nyiso)


def archive(tmp_path, rows, day='20260701'):
    path = tmp_path / 'prices.zip'
    with ZipFile(path, 'w') as bundle:
        bundle.writestr(
            f'{day}damlbmp_zone.csv',
            'Time Stamp,Name,LBMP ($/MWHr)\n' + '\n'.join(rows) + '\n',
        )
    return path


def test_filters_zone_sorts_hours_and_converts_units(tmp_path):
    path = archive(tmp_path, [
        '07/01/2026 01:00,N.Y.C.,250',
        '07/01/2026 00:00,WEST,900',
        '07/01/2026 00:00,N.Y.C.,-25',
    ])
    result = nyiso.clean_archive(path, 'N.Y.C.', '2026-07')
    assert result.to_dict('list') == {
        'timestamp': ['2026-07-01T04:00:00Z', '2026-07-01T05:00:00Z'],
        'zone': ['N.Y.C.', 'N.Y.C.'],
        'price_usd_per_mwh': [-25, 250],
        'price_usd_per_kwh': [-0.025, 0.25],
    }


@pytest.mark.parametrize('rows, message', [
    (['07/01/2026 00:00,N.Y.C.,'], 'price'),
    (['07/01/2026 00:00,N.Y.C.,inf'], 'price'),
    (['07/01/2026 00:00,WEST,30'], 'zone'),
    (['07/01/2026 00:00,N.Y.C.,30'] * 2, 'duplicate'),
])
def test_rejects_invalid_inputs(tmp_path, rows, message):
    with pytest.raises(ValueError, match=message):
        nyiso.clean_archive(archive(tmp_path, rows), 'N.Y.C.', '2026-07')


def test_preserves_both_fall_back_hours(tmp_path):
    path = archive(tmp_path, [
        '11/01/2026 00:00,N.Y.C.,10',
        '11/01/2026 01:00,N.Y.C.,20',
        '11/01/2026 01:00,N.Y.C.,30',
        '11/01/2026 02:00,N.Y.C.,40',
    ], day='20261101')
    result = nyiso.clean_archive(path, 'N.Y.C.', '2026-11')
    assert result.timestamp.tolist() == [
        '2026-11-01T04:00:00Z', '2026-11-01T05:00:00Z',
        '2026-11-01T06:00:00Z', '2026-11-01T07:00:00Z',
    ]
