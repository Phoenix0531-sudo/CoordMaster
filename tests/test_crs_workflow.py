"""CRS-first contract tests; reference geometry, not precision certification."""
import pytest

from core import CoordinateConverterCore


def test_prepared_crs_handles_mixed_heights_without_replacing_operation_metadata():
    core = CoordinateConverterCore()
    core.convert_crs(0, 0, 0, 4979, 4978)
    metadata = core.last_operation.copy()
    convert = core.prepare_crs(4326, 32650, record_operation=False)
    assert convert(117, 0, None) == pytest.approx((500000, 0))
    assert convert(117, 0, 42) == pytest.approx((500000, 0, 42))
    for x, y, z in ((181, 0, 42), (117, 91, None), (117, float('nan'), None)):
        with pytest.raises(ValueError):
            convert(x, y, z)
    assert core.last_operation == metadata


def test_geographic_same_kind_different_crs():
    core = CoordinateConverterCore()
    result = core.convert_point(0, 0, 0, "geodetic", "geodetic", "EPSG:4326", "EPSG:4490")
    assert result == pytest.approx((0, 0, 0))


def test_equator_ecef_reference():
    result = CoordinateConverterCore().convert_crs(0, 0, 0, "EPSG:4979", "EPSG:4978")
    assert result == pytest.approx((6378137, 0, 0), abs=1e-8)


def test_utm_central_meridian_and_height():
    result = CoordinateConverterCore().convert_crs(117, 0, 42, "EPSG:4326", "EPSG:32650")
    assert result == pytest.approx((500000, 0, 42), abs=1e-7)


@pytest.mark.parametrize("source,target", [(4326, 4978), (4326, 4979), (4978, 4326)])
def test_missing_third_coordinate_is_not_zero(source, target):
    with pytest.raises(ValueError, match="explicit height"):
        CoordinateConverterCore().convert_crs(0, 0, None, source, target)


def test_actual_operation_metadata():
    core = CoordinateConverterCore()
    core.convert_crs(117, 0, None, 4326, 32650)
    assert "UTM zone 50N" in core.last_operation["description"]
    # PROJ's last-used pipeline may report unknown (-1), even when the
    # preselection transformer advertises zero. Never manufacture accuracy.
    from pyproj import CRS

    from core import _transformer
    actual = _transformer(CRS(4326), CRS(32650)).get_last_used_operation().accuracy
    assert core.last_operation["accuracy_metres"] == (actual if actual >= 0 else None)


def test_non_degree_geographic_crs_is_explicitly_rejected():
    with pytest.raises(ValueError, match="non-degree"):
        CoordinateConverterCore().convert_crs(0, 0, None, 4807, 4326)


def test_2d_stays_2d():
    assert len(CoordinateConverterCore().convert_crs(117, 0, None, 4326, 32650)) == 2


def test_csv_crs_mode_preserves_height_and_requires_ecef_z(tmp_path):
    from batch_dialog import CsvWorker
    source = tmp_path / "input.csv"
    output = tmp_path / "output.csv"
    source.write_text("0,117,42\n0,117\n", encoding="utf-8")
    worker = CsvWorker(CoordinateConverterCore(),
                       (str(source), str(output), "geodetic", "plane", "EPSG:4326", "EPSG:32650"),
                       crs_mode=True)
    worker.run()
    assert output.read_text().splitlines() == ["500000.000000,0.000000,42.000000", "500000.000000,0.000000,"]
    worker = CsvWorker(CoordinateConverterCore(),
                       (str(source), str(output), "geodetic", "ecef", "EPSG:4326", "EPSG:4978"),
                       crs_mode=True)
    worker.run()
    assert len(output.read_text().splitlines()) == 1


def test_projected_same_kind_different_crs():
    result = CoordinateConverterCore().convert_point(
        500000, 0, 0, "plane", "plane", "EPSG:32650", "EPSG:32651"
    )
    assert result[0] < 0
    assert result[1] == pytest.approx(0)
