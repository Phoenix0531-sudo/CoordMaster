"""Engineering CSV preservation contracts; direct workers retain legacy defaults."""
import csv

import pytest

from batch_dialog import CsvWorker
from core import CoordinateConverterCore


def run_worker(tmp_path, rows, *, header=True, append=True):
    source, output = tmp_path / 'source.csv', tmp_path / 'output.csv'
    with source.open('w', newline='', encoding='utf-8') as stream:
        csv.writer(stream).writerows(rows)
    worker = CsvWorker(CoordinateConverterCore(),
                       (str(source), str(output), 'geodetic', 'plane', 'EPSG:4326', 'EPSG:32650'),
                       crs_mode=True, columns=(3, 1, 2), has_header=header, append=append)
    errors = []
    worker.failed.connect(errors.append)
    worker.run()
    return worker, output, errors


def test_append_preserves_attributes_errors_and_collision(tmp_path):
    rows = [['id', 'lon', 'h', 'lat', 'result_E'],
            ['井A', '117', '42', '0', '备注,含"引号"'],
            ['bad', 'invalid', '', '0', '保留'],
            ['', '', '', '', '']]
    worker, output, errors = run_worker(tmp_path, rows)
    assert not errors
    with output.open(newline='', encoding='utf-8') as stream:
        result = list(csv.reader(stream))
    assert result[0] == rows[0] + ['result_E_2', 'result_N', 'result_h', 'conversion_status', 'conversion_error']
    assert result[1] == rows[1] + ['500000.000000', '0.000000', '42.000000', 'ok', '']
    assert result[2][:5] == rows[2]
    assert result[2][5:9] == ['', '', '', 'error']
    assert result[2][9]
    assert result[3][:5] == rows[3]
    assert result[3][-2:] == ['blank', '']
    assert worker.stats == {'success': 1, 'failed': 1, 'blank': 1, 'header': 1}


def test_headerless_and_legacy(tmp_path):
    rows = [['A', '117', '', '0'], ['B', 'bad', '42', '0']]
    _, output, errors = run_worker(tmp_path, rows, header=False)
    assert not errors
    with output.open(newline='', encoding='utf-8') as stream:
        result = list(csv.reader(stream))
    assert len(result) == 2
    assert result[0] == rows[0] + ['500000.000000', '0.000000', '', 'ok', '']
    _, output, errors = run_worker(tmp_path, rows, header=False, append=False)
    assert not errors
    assert output.read_text().strip() == '500000.000000,0.000000,'


@pytest.mark.parametrize('target,kind,manual', [
    ('EPSG:4978', 'ecef', None),
    ('EPSG:32650', 'plane', {'dx': 1, 'dy': 2, 'dz': 3, 'rx': 0, 'ry': 0, 'rz': 0, 's': 0,
                               'direction': 'forward', 'convention': 'position_vector'}),
    ('EPSG:4326', 'geodetic', None),
])
def test_dimensions_manual_and_missing_height(tmp_path, target, kind, manual):
    source, output = tmp_path / 'source.csv', tmp_path / 'output.csv'
    source.write_text('id,lon,h,lat\nA,117,42,0\nB,117,,0\n', encoding='utf-8')
    core = CoordinateConverterCore()
    worker = CsvWorker(core, (str(source), str(output), 'geodetic', kind, 'EPSG:4326', target),
                       crs_mode=True, columns=(3, 1, 2), has_header=True, manual=manual, append=True)
    worker.run()
    with output.open(newline='', encoding='utf-8') as stream:
        rows = list(csv.reader(stream))
    assert rows[1][:4] == ['A', '117', '42', '0']
    assert list(map(float, rows[1][4:7])) == pytest.approx(
        core.convert_crs(117, 0, 42, 'EPSG:4326', target, manual=manual), abs=1e-6)
    assert rows[2][-2] == ('error' if manual or kind == 'ecef' else 'ok')
    if kind == 'geodetic':
        assert rows[0][4:7] == ['result_lon', 'result_lat', 'result_h']
    if kind == 'ecef':
        assert rows[0][4:7] == ['result_X', 'result_Y', 'result_Z']


def test_append_cancellation_preserves_output(tmp_path):
    source, output = tmp_path / 'source.csv', tmp_path / 'output.csv'
    source.write_text('0,117,42\n', encoding='utf-8')
    output.write_text('original', encoding='utf-8')
    worker = CsvWorker(CoordinateConverterCore(),
                       (str(source), str(output), 'geodetic', 'plane', 4326, 32650),
                       crs_mode=True, append=True)
    checks = iter([False, False, True])
    worker.isInterruptionRequested = lambda: next(checks, True)
    worker.run()
    assert output.read_text() == 'original'


def test_ragged_records_reject_without_replacing_output(tmp_path):
    output = tmp_path / 'output.csv'
    output.write_text('original', encoding='utf-8')
    _, _, errors = run_worker(tmp_path, [['id', 'lon', 'h', 'lat'], ['A', '117', '42', '0', 'extra']])
    assert errors
    assert output.read_text() == 'original'
