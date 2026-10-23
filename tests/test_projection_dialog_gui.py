# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""GUI-level coverage for ProjectionDialog's interactive methods.

These exercise the dialog's own button-driven logic:
  - calculate_central_meridian (zone -> central meridian for GK3/GK6/UTM, range guard)
  - on_projection_button_click (page switch + field enable/disable per projection)
  - save_settings / load_settings (JSON round-trip, missing-file fallback)
  - _validate_custom_crs (valid / empty / invalid branches)
  - closeEvent (delegates to save_settings)

We never show the dialog on screen (offscreen Qt). QMessageBox is monkeypatched
to no-op stubs so information/warning/critical calls don't block.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _ensure_qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def _make_dialog(tmp_path, monkeypatch):
    """Build a ProjectionDialog whose JSON settings file lives in tmp_path.

    The dialog reads/writes projection_settings.json in the CWD, so we chdir
    into tmp_path for isolation and restore afterwards.
    """
    _ensure_qt_app()
    # Stub every QMessageBox static so no dialog blocks the event loop.
    import PySide6.QtWidgets as qtw

    from signals import ProjectionDialog

    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(qtw.QMessageBox, name, staticmethod(lambda *a, **k: 0))

    cwd = Path.cwd()
    os.chdir(tmp_path)
    try:
        dlg = ProjectionDialog()
    finally:
        os.chdir(cwd)
    return dlg


# ---------------------------------------------------------------------------
# calculate_central_meridian
# ---------------------------------------------------------------------------


def test_calculate_central_meridian_gk3(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    page = dlg.projection_pages["Gauss-Krüger Projection 3"]
    page["zone_input"].setText("3")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "9"  # 3*3


def test_calculate_central_meridian_gk6(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    dlg.current_projection = "Gauss-Krüger Projection 6"
    page = dlg.projection_pages["Gauss-Krüger Projection 6"]
    page["zone_input"].setText("20")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "117"  # 20*6-3


def test_calculate_central_meridian_utm(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    dlg.current_projection = "UTM"
    page = dlg.projection_pages["UTM"]
    page["zone_input"].setText("50")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "117"  # 50*6-183


def test_calculate_central_meridian_utm_out_of_range_no_update(tmp_path, monkeypatch):
    """Zone 0 / 61 must trigger warning and NOT update the central meridian field."""
    dlg = _make_dialog(tmp_path, monkeypatch)
    dlg.current_projection = "UTM"
    page = dlg.projection_pages["UTM"]
    page["zone_input"].setText("0")
    page["central_meridian_input"].setText("SENTINEL")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "SENTINEL"  # unchanged

    page["zone_input"].setText("61")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "SENTINEL"


def test_calculate_central_meridian_gk_non_positive_no_update(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    page = dlg.projection_pages["Gauss-Krüger Projection 3"]
    page["zone_input"].setText("0")
    page["central_meridian_input"].setText("SENTINEL")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "SENTINEL"


def test_calculate_central_meridian_non_digit_no_update(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    dlg.current_projection = "UTM"
    page = dlg.projection_pages["UTM"]
    page["zone_input"].setText("abc")
    page["central_meridian_input"].setText("SENTINEL")
    dlg.calculate_central_meridian()
    assert page["central_meridian_input"].text() == "SENTINEL"


# ---------------------------------------------------------------------------
# on_projection_button_click (page switch + field enable/disable)
# ---------------------------------------------------------------------------


def test_on_projection_button_click_switches_page(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    # Click the UTM button via its signal path.
    for btn in dlg.button_group.buttons():
        if btn.text() == "UTM":
            btn.click()
            break
    assert dlg.current_projection == "UTM"
    assert dlg.stacked_widget.currentIndex() == dlg.projection_types.index("UTM")


def test_on_projection_button_click_epsg3857_disables_fields(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    for btn in dlg.button_group.buttons():
        if btn.text() == "EPSG 3857":
            btn.click()
            break
    page = dlg.projection_pages["EPSG 3857"]
    assert not page["zone_input"].isEnabled()
    assert not page["central_meridian_input"].isEnabled()


def test_on_projection_button_click_custom_crs_early_return(tmp_path, monkeypatch):
    """Custom CRS has no zone/CM page; clicking it must not raise."""
    dlg = _make_dialog(tmp_path, monkeypatch)
    for btn in dlg.button_group.buttons():
        if btn.text() == "Custom CRS":
            btn.click()
            break
    assert dlg.current_projection == "Custom CRS"
    assert dlg.stacked_widget.currentIndex() == dlg.projection_types.index("Custom CRS")


def test_on_projection_button_click_gk3_enables_zone_and_cm(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    for btn in dlg.button_group.buttons():
        if btn.text() == "Gauss-Krüger Projection 3":
            btn.click()
            break
    page = dlg.projection_pages["Gauss-Krüger Projection 3"]
    assert page["zone_input"].isEnabled()
    assert page["central_meridian_input"].isEnabled()


# ---------------------------------------------------------------------------
# save_settings / load_settings round-trip
# ---------------------------------------------------------------------------


def test_save_then_load_settings_round_trip(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    # Mutate UTM settings, then save, then build a fresh dialog and reload.
    utm = dlg.projection_pages["UTM"]
    utm["zone_input"].setText("50")
    utm["central_meridian_input"].setText("117")
    utm["hemisphere_combo"].setCurrentText("southern")

    monkeypatch.chdir(tmp_path)
    dlg.save_settings()
    assert (tmp_path / "config" / "projection_settings.json").exists()

    dlg2 = _make_dialog(tmp_path, monkeypatch)  # constructor calls load_settings
    utm2 = dlg2.projection_pages["UTM"]
    assert utm2["zone_input"].text() == "50"
    assert utm2["central_meridian_input"].text() == "117"
    assert utm2["hemisphere_combo"].currentText() == "southern"


def test_load_settings_missing_file_falls_back_to_defaults(tmp_path, monkeypatch):
    """No projection_settings.json -> load_settings must not crash; defaults apply."""
    assert not (tmp_path / "config" / "projection_settings.json").exists()
    dlg = _make_dialog(tmp_path, monkeypatch)
    # Defaults come from _DEFAULT_PROJECTION_DATA via load_external_data.
    assert dlg.projection_data  # non-empty
    assert "UTM" in dlg.projection_data


def test_load_settings_corrupt_json_falls_back(tmp_path, monkeypatch):
    (tmp_path / "config" / "projection_settings.json").write_text("{ not valid json", encoding="utf-8")
    dlg = _make_dialog(tmp_path, monkeypatch)
    assert "UTM" in dlg.projection_data


# ---------------------------------------------------------------------------
# _validate_custom_crs
# ---------------------------------------------------------------------------


def test_validate_custom_crs_valid(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    crs_input = dlg.projection_pages["Custom CRS"]["crs_string_input"]
    crs_input.setText("EPSG:4326")
    dlg._validate_custom_crs()  # must not raise


def test_validate_custom_crs_empty_warns(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    crs_input = dlg.projection_pages["Custom CRS"]["crs_string_input"]
    crs_input.setText("   ")
    dlg._validate_custom_crs()  # must not raise


def test_validate_custom_crs_invalid(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    crs_input = dlg.projection_pages["Custom CRS"]["crs_string_input"]
    crs_input.setText("+proj=does_not_exist")
    dlg._validate_custom_crs()  # must not raise


# ---------------------------------------------------------------------------
# closeEvent
# ---------------------------------------------------------------------------


def test_close_event_saves_settings(tmp_path, monkeypatch):
    dlg = _make_dialog(tmp_path, monkeypatch)
    # closeEvent delegates to save_settings; verify a file is written.
    from PySide6.QtCore import QEvent

    monkeypatch.chdir(tmp_path)
    dlg.closeEvent(QEvent(QEvent.Type.Close))
    assert (tmp_path / "config" / "projection_settings.json").exists()
