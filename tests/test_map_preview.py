# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase 4 (v0.3.0) regression tests: offline QPainter map preview.

Covers:
1. `_MapCanvas` coordinate transforms are exact inverses (pixel → lon/lat
   round-trips to <1e-9 deg), so canvas clicks resolve to the correct
   geographic coordinate instead of a half-cell off.
2. Out-of-range points are clipped / not drawn (no crash, no off-canvas
   exception).
3. `MapPreviewDialog` loads `SignalHandler.last_input_geodetic` /
   `last_output_geodetic` and plots them on the canvas with correct colors
   (blue input / red output).
4. With no geodetic captured yet, the dialog surfaces a status hint rather
   than crashing on None.
5. Manual entry of a non-numeric lon/lat surfaces a status error instead
   of raising ValueError into the event loop.
6. The 「文件」menu has a 「地图预览…」 action wired to
   `show_map_preview`.
7. `perform_conversion` on a geodetic→ECEF (input is geodetic) and an
   ECEF→geodetic (output is geodetic) path records the captured lon/lat in
   `last_input_geodetic` / `last_output_geodetic` respectively — the map only
   ever sees real geographic coordinates.
8. `show_map_preview` constructs the dialog and bubbles a captured geodetic
   point through to the canvas point list (end-to-end wiring).
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def app_and_window():
    from PySide6.QtWidgets import QApplication

    from main import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    yield win
    win.deleteLater()
    app.processEvents()


# --------------------------------------------------------------------------
# 1. Canvas coordinate round-trip is exact
# --------------------------------------------------------------------------
def test_canvas_coordinate_roundtrip_is_exact(app_and_window):
    """Coordinate math is pure in the passed QRect — no widget show/grab
    needed (offscreen paint of bare top-level widget crashes with
    STATUS_STACK_BUFFER_OVERRUN on this env). Use an explicit synthetic rect.
    Fixture ensures QApplication exists before constructing _MapCanvas."""
    from PySide6.QtCore import QRect

    from map_preview import _MapCanvas

    c = _MapCanvas()  # never shown; only exercises pure funcs.
    r = QRect(0, 0, 520, 340)
    for lon_deg, lat_deg in [(0.0, 0.0), (116.4, 39.9), (-180.0, 90.0), (180.0, -90.0)]:
        x = c._x(lon_deg, r)
        y = c._y(lat_deg, r)
        assert abs(c._inv_x(x, r) - lon_deg) < 1e-9
        assert abs(c._inv_y(y, r) - lat_deg) < 1e-9


# --------------------------------------------------------------------------
# 2. Out-of-range points are clipped (no paint needed — verified via
#    visible_points() helper, the same filter paintEvent uses).
# --------------------------------------------------------------------------
def test_out_of_range_points_are_clipped(app_and_window):
    from map_preview import _MapCanvas

    c = _MapCanvas()
    c.set_points([(9999.0, 9999.0, "garbage", "#FF0000"), (116.4, 39.9, "北京", "#0969DA")])
    vis = c.visible_points()
    assert len(vis) == 1, vis
    assert vis[0][:2] == (116.4, 39.9)


# --------------------------------------------------------------------------
# 3. Dialog loads captured geodetic points with correct colors
# --------------------------------------------------------------------------
def test_dialog_loads_captured_geodetic_points(app_and_window):
    from map_preview import MapPreviewDialog

    sh = app_and_window.signals
    sh.last_input_geodetic = (116.4, 39.9)
    sh.last_output_geodetic = (117.0, 40.0)

    dlg = MapPreviewDialog(sh)
    pts = list(dlg.canvas._points)
    # Two points, input first (blue), output second (red).
    assert len(pts) == 2, pts
    assert pts[0][:2] == (116.4, 39.9) and pts[0][3] == "#0969DA", pts
    assert pts[1][:2] == (117.0, 40.0) and pts[1][3] == "#CF222E", pts


# --------------------------------------------------------------------------
# 4. No geodetic captured → status hint, no crash
# --------------------------------------------------------------------------
def test_dialog_no_captured_point_surfaces_hint(app_and_window):
    from map_preview import MapPreviewDialog

    sh = app_and_window.signals
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None

    dlg = MapPreviewDialog(sh)
    assert dlg.canvas._points == []
    assert "尚无经纬记录" in dlg.status.text()


# --------------------------------------------------------------------------
# 5. Non-numeric manual entry surfaces error, no exception
# --------------------------------------------------------------------------
def test_dialog_manual_non_numeric_surfaces_error(app_and_window):
    from map_preview import MapPreviewDialog

    sh = app_and_window.signals
    dlg = MapPreviewDialog(sh)
    n_before = len(dlg.canvas._points)
    dlg.lon_edit.setText("not a number")
    dlg.lat_edit.setText("also bad")
    dlg._on_plot_manual()  # must not raise
    assert "十进制" in dlg.status.text()
    assert len(dlg.canvas._points) == n_before  # nothing added


# --------------------------------------------------------------------------
# 6. File menu wires up the map preview action
# --------------------------------------------------------------------------
def test_menu_has_map_preview_action(app_and_window):
    actions = [a.text() for a in app_and_window.ui.menu.actions()]
    assert "地图预览…" in actions, actions


# --------------------------------------------------------------------------
# 7. perform_conversion captures geodetic points end-to-end
# --------------------------------------------------------------------------
def test_perform_conversion_geodetic_input_captures_input_geodetic(app_and_window):
    """geodetic → ECEF: source is geodetic, target ECEF. The input lon/lat must
    land in last_input_geodetic; output is ECEF (no geodetic) so
    last_output_geodetic stays None."""
    sh = app_and_window.signals
    # Reset state.
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None

    win = app_and_window
    # Source = geodetic page. Input MUST be DMS (度:分:秒X) — the engine's
    # convert_dms_to_decimal rejects plain decimal and perform_conversion's
    # except path would leave last_input_geodetic None.
    win.ui.stackedWidget_1.setCurrentIndex(1)
    win.ui.lineEdit_6.setText("39:54:0N")  # == 39.9
    win.ui.lineEdit_7.setText("116:24:0E")  # == 116.4
    win.ui.lineEdit_8.setText("50")
    # Target = ECEF page.
    win.ui.stackedWidget_2.setCurrentIndex(0)
    # WGS84 both sides.
    win.ui.comboBox_3.setCurrentText("WGS84")
    win.ui.comboBox_4.setCurrentText("WGS84")

    sh.perform_conversion()

    lon, lat = sh.last_input_geodetic
    assert abs(lat - 39.9) < 1e-6, (lat, lon)
    assert abs(lon - 116.4) < 1e-6, (lat, lon)
    # Output was ECEF → no geodetic output captured.
    assert sh.last_output_geodetic is None


def test_perform_conversion_ecef_to_geodetic_captures_output_geodetic(app_and_window):
    """ECEF → geodetic: source ECEF, target geodetic. display_geodetic is the
    funnel for the geodetic output path, so last_output_geodetic must record
    the recovered lon/lat even when source isn't geodetic."""
    sh = app_and_window.signals
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None

    win = app_and_window
    # Use the known WGS84 Beijing ECEF vector from earlier phases.
    win.ui.stackedWidget_1.setCurrentIndex(0)
    win.ui.lineEdit.setText("-2178657.083")
    win.ui.lineEdit_4.setText("4388876.234")
    win.ui.lineEdit_5.setText("4069505.748")
    # Target = geodetic page.
    win.ui.stackedWidget_2.setCurrentIndex(1)
    win.ui.comboBox_3.setCurrentText("WGS84")
    win.ui.comboBox_4.setCurrentText("WGS84")

    sh.perform_conversion()

    lon, lat = sh.last_output_geodetic
    assert abs(lat - 39.9) < 1e-3, (lat, lon)
    assert abs(lon - 116.4) < 1e-3, (lat, lon)
    # Source was ECEF → no input geodetic captured.
    assert sh.last_input_geodetic is None


# --------------------------------------------------------------------------
# 8. show_map_preview constructs the dialog and bubbles a captured point
# --------------------------------------------------------------------------
def test_show_map_preview_bubbles_captured_point_through(app_and_window):

    import map_preview

    sh = app_and_window.signals
    sh.last_input_geodetic = (116.4, 39.9)
    sh.last_output_geodetic = None

    constructed = {}

    def fake_exec(self):
        constructed["dlg"] = self
        return 0

    original = map_preview.MapPreviewDialog.exec
    map_preview.MapPreviewDialog.exec = fake_exec
    try:
        app_and_window.signals.show_map_preview()
    finally:
        map_preview.MapPreviewDialog.exec = original

    dlg = constructed.get("dlg")
    assert isinstance(dlg, map_preview.MapPreviewDialog)
    pts = list(dlg.canvas._points)
    assert len(pts) == 1
    assert pts[0][:2] == (116.4, 39.9)
    assert pts[0][3] == "#0969DA"


# --------------------------------------------------------------------------
# 9. hover tooltip wiring on the dialog (Phase 4 升级)
# --------------------------------------------------------------------------
def test_dialog_hover_moved_updates_cursor_label(app_and_window):
    """dialog canvas.hover_moved -> cursor_label 显示当前 (lon, lat)。"""
    import map_preview

    sh = app_and_window.signals
    sh.last_input_geodetic = (116.4, 39.9)
    sh.last_output_geodetic = None
    constructed = {}

    def fake_exec(self):
        constructed["dlg"] = self
        return 0

    original = map_preview.MapPreviewDialog.exec
    map_preview.MapPreviewDialog.exec = fake_exec
    try:
        app_and_window.signals.show_map_preview()
    finally:
        map_preview.MapPreviewDialog.exec = original

    dlg = constructed["dlg"]
    dlg.canvas.hover_moved.emit(116.4, 39.9)
    assert "116.4" in dlg.cursor_label.text() and "39.9" in dlg.cursor_label.text()
    dlg.canvas.hover_left.emit()
    assert "离开" in dlg.cursor_label.text()


def test_dialog_canvas_has_mouse_tracking(app_and_window):
    """MapPreviewDialog 的画布也开启了全局鼠标追踪。"""
    import map_preview

    sh = app_and_window.signals
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None
    constructed = {}

    def fake_exec(self):
        constructed["dlg"] = self
        return 0

    original = map_preview.MapPreviewDialog.exec
    map_preview.MapPreviewDialog.exec = fake_exec
    try:
        app_and_window.signals.show_map_preview()
    finally:
        map_preview.MapPreviewDialog.exec = original

    assert constructed["dlg"].canvas.hasMouseTracking()
