"""Explicit user operation numerical contract, independent of legacy defaults."""
import pytest
from pyproj import Transformer

from core import CoordinateConverterCore


def parameters(**overrides):
    return dict(dx=1., dy=2., dz=3., rx=0., ry=0., rz=0., s=0.,
                convention="position_vector", direction="forward", **overrides)


def test_help_manual_example():
    spec = parameters()
    spec.update(dy=0., dz=0.)
    result = CoordinateConverterCore().convert_crs(6378137, 0, 0, 4978, 4978, manual=spec)
    assert result == pytest.approx((6378138, 0, 0), abs=1e-8)


def test_translation_and_inverse():
    core = CoordinateConverterCore()
    spec = parameters()
    xyz = core.convert_crs(116.4, 39.9, 50, 4326, 4978)
    actual = core.convert_crs(116.4, 39.9, 50, 4326, 4978, manual=spec)
    assert actual == pytest.approx(tuple(v + d for v, d in zip(xyz, (1, 2, 3))), abs=1e-8)
    assert core.last_operation['accuracy_metres'] is None
    assert 'helmert' in core.last_operation['pipeline']
    spec['direction'] = 'inverse'
    assert core.convert_crs(*actual, 4978, 4326, manual=spec) == pytest.approx((116.4, 39.9, 50), abs=1e-6)


@pytest.mark.parametrize('convention', ['position_vector', 'coordinate_frame'])
def test_rotation_against_proj(convention):
    core = CoordinateConverterCore()
    spec = parameters()
    spec.update(rx=.4, ry=-.8, rz=1.2, s=2.5, convention=convention)
    reference = Transformer.from_pipeline(
        f'+proj=helmert +x=1 +y=2 +z=3 +rx=.4 +ry=-.8 +rz=1.2 +s=2.5 +convention={convention} +exact')
    xyz = (-2178657., 4388876., 4069505.)
    actual = core.convert_crs(*xyz, 4978, 4978, manual=spec)
    assert actual == pytest.approx(reference.transform(*xyz), abs=1e-8)
    spec['direction'] = 'inverse'
    assert core.convert_crs(*actual, 4978, 4978, manual=spec) == pytest.approx(xyz, abs=1e-8)


def test_manual_requires_height_and_rejects_invalid():
    core = CoordinateConverterCore()
    with pytest.raises(ValueError, match='height'):
        core.convert_crs(117, 0, None, 4326, 32650, manual=parameters())
    spec = parameters()
    spec['dx'] = float('nan')
    with pytest.raises(ValueError):
        core.convert_crs(117, 0, 42, 4326, 32650, manual=spec)


def test_manual_csv_matches_single_point(tmp_path):
    from PySide6.QtWidgets import QApplication

    from batch_dialog import CsvWorker
    app = QApplication.instance() or QApplication([])
    source, output = tmp_path / 'in.csv', tmp_path / 'out.csv'
    source.write_text('0,117,42\n', encoding='utf-8')
    core = CoordinateConverterCore()
    spec = parameters()
    worker = CsvWorker(core, (str(source), str(output), 'geodetic', 'ecef', 'EPSG:4326', 'EPSG:4978'),
                       crs_mode=True, columns=(0, 1, 2), manual=spec)
    worker.run()
    actual = tuple(map(float, output.read_text().strip().split(',')))
    assert actual == pytest.approx(core.convert_crs(117, 0, 42, 4326, 4978, manual=spec), abs=1e-6)
    app.processEvents()


@pytest.mark.parametrize('changes', [{'direction': 'wrong'}, {'convention': 'wrong'}, {'s': -1000000}])
def test_invalid_operation_rejected(changes):
    spec = parameters()
    spec.update(changes)
    with pytest.raises(ValueError):
        CoordinateConverterCore().convert_crs(117, 0, 42, 4326, 4978, manual=spec)


def test_non_wgs84_manual_rejected():
    with pytest.raises(ValueError, match='WGS84'):
        CoordinateConverterCore().convert_crs(117, 0, 42, 4490, 4978, manual=parameters())


def test_projection_editor_applies_only_selected_side():
    from PySide6.QtWidgets import QApplication

    from main import MainWindow
    from signals import AppliedProjectionDialog
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    dialog = AppliedProjectionDialog(window)
    dialog.projection.setCurrentText('UTM')
    dialog.zone.setValue(50)
    dialog.apply_crs()
    assert window.source_crs == 'EPSG:4326'
    assert window.target_crs == 'EPSG:32650'
    assert not window.ui.copyResult.isEnabled()
    cancelled = AppliedProjectionDialog(window)
    cancelled.zone.setValue(51)
    cancelled.reject()
    assert window.target_crs == 'EPSG:32650'
    source = AppliedProjectionDialog(window)
    source.side.setCurrentIndex(0)
    source.projection.setCurrentText('Gauss-Krüger-3')
    source.zone.setValue(39)
    assert '+lon_0=117' in source.validate_crs()
    source.apply_crs()
    assert '+lon_0=117' in window.source_crs
    assert window.target_crs == 'EPSG:32650'
    invalid = AppliedProjectionDialog(window)
    invalid.zone.setValue(61)
    invalid.apply_crs()
    assert window.target_crs == 'EPSG:32650'
    switched = AppliedProjectionDialog(window)
    switched.projection.setCurrentText('Gauss-Krüger-6')
    assert switched.zone.value() == 20
    assert '+lon_0=117' in switched.validate_crs()
    assert switched.full_definition.isHidden()
    switched.reject()
    assert window.target_crs == 'EPSG:32650'
    invalid.projection.setCurrentText('Custom CRS')
    invalid.definition.setPlainText('not a CRS')
    assert invalid.validate_crs() is None
    window.close()
    app.processEvents()


def test_projected_adapter_roundtrip():
    core = CoordinateConverterCore()
    spec = parameters()
    result = core.convert_crs(117, 0, 42, 4326, 32650, manual=spec)
    spec['direction'] = 'inverse'
    assert core.convert_crs(*result, 32650, 4326, manual=spec) == pytest.approx((117, 0, 42), abs=1e-6)


def test_saved_draft_does_not_replace_active_operation():
    from PySide6.QtWidgets import QApplication

    from datum_dialog import ManualOperationDialog
    from main import MainWindow

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.manual_operation = parameters()
    active = dict(window.manual_operation)
    editor = ManualOperationDialog(window)
    try:
        editor.spins['dx'].setValue(8)
        assert editor.save_parameters()
        assert window.manual_operation == active
        editor.reject()
        reopened = ManualOperationDialog(window)
        try:
            assert reopened.enabled.isChecked()
            assert reopened.spins['dx'].value() == 8
            assert window.manual_operation == active
            reopened.apply_operation()
            assert window.manual_operation['dx'] == 8
        finally:
            reopened.close()
    finally:
        editor.close()
        window.close()
        app.processEvents()


def test_manual_editor_cancel_and_apply():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from datum_dialog import ManualOperationDialog
    from main import MainWindow
    window = MainWindow()
    dialog = ManualOperationDialog(window)
    dialog.mode.setCurrentIndex(1)
    dialog.spins['dx'].setValue(1)
    dialog.reject()
    assert window.manual_operation is None
    dialog = ManualOperationDialog(window)
    dialog.spins['dx'].setValue(1)
    assert dialog.save_parameters()
    assert window.manual_operation is None
    dialog.mode.setCurrentIndex(1)
    dialog.apply_operation()
    assert window.manual_operation['dx'] == 1
    assert not window.ui.copyResult.isEnabled()
    loaded = ManualOperationDialog(window)
    assert loaded.spins['dx'].value() == 1
    window.close()
    app.processEvents()
