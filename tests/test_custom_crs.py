# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase 1 (v0.2.0) regression tests: Custom CRS (EPSG / PROJ string) input.

The Custom CRS panel lets a user type any CRS string and have core accept it
verbatim — exposing the engine's generic CRS support without changing
combobox_5 / _6 in Qt Designer (ui.py is generated; edits there are stripped
on the next `pyside6-uic` regeneration).

We bypass the modal ProjectionDialog (it would block the event loop) by
setting SignalHandler.projection_params directly — exactly what the dialog's
Accept branch does.

Cases covered:
1. get_crs_definition returns an EPSG code string as-is.
2. get_crs_definition returns a full PROJ string as-is.
3. Empty / whitespace Custom CRS string raises ValueError (fail-fast, since
   otherwise pyproj would treat source == target as identity and silently
   return raw inputs like the historical P0 #5 bug class).
4. Invalid CRS string (e.g. EPSG:999999 — does not exist) raises ValueError.
5. SignalHandler.__init__ appends "Custom CRS" to comboBox_5 and comboBox_6
   — without it the panel option exists but the main-window projection
   dropdown does not, breaking the end-to-end flow.
6. ProjectionDialog default Custom CRS is EPSG:4326 (smooth path for a fresh
   install with no projection_settings.json yet).
7. End-to-end through the actual UI: geodetic -> Web Mercator (EPSG:3857 by
   raw CRS string via Custom CRS) gives real projected x/y, NOT raw
   (lon, lat) of the same identity-transform silent bug.
"""

import os
import sys
from pathlib import Path

# Set offscreen before any Qt import so the test runs headless on CI.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _set_combo(box, text):
    """Select the combo row whose display text equals `text`."""
    idx = box.findText(text)
    assert idx >= 0, f"combo has no item {text!r}; items={[box.itemText(i) for i in range(box.count())]}"
    box.setCurrentIndex(idx)


# Fixture re-shares the same QApplication as test_qt_e2e.py via instance-or-create.
@pytest.fixture
def mainwindow():
    from PySide6.QtWidgets import QApplication

    from main import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    yield win
    win.deleteLater()
    app.processEvents()


def test_get_crs_definition_custom_crs_returns_epsg_verbatim():
    """Custom CRS short-circuits the ellipsoid / projection template and returns the raw string."""
    from signals import SignalHandler

    handler = SignalHandler.__new__(SignalHandler)  # avoid building GUI in this unit test
    handler.projection_params = {}
    out = handler.get_crs_definition("WGS84", "Custom CRS", {"crs_string": "EPSG:4326"})
    assert out == "EPSG:4326"


def test_get_crs_definition_custom_crs_accepts_full_proj_string():
    """A full PROJ string (not just EPSG code) also passes through verbatim."""
    from signals import SignalHandler

    handler = SignalHandler.__new__(SignalHandler)
    handler.projection_params = {}
    s = "+proj=utm +zone=50 +south +datum=WGS84 +units=m +no_defs"
    out = handler.get_crs_definition("WGS84", "Custom CRS", {"crs_string": s})
    assert out == s


def test_get_crs_definition_custom_crs_empty_raises():
    """Empty / whitespace Custom CRS must raise ValueError (not pass-through to identity transform)."""
    from signals import SignalHandler

    handler = SignalHandler.__new__(SignalHandler)
    handler.projection_params = {}
    with pytest.raises(ValueError, match="Custom CRS"):
        handler.get_crs_definition("WGS84", "Custom CRS", {"crs_string": "   "})


def test_get_crs_definition_custom_crs_invalid_raises():
    """Invalid CRS string (e.g. a non-existent EPSG code) surfaces ValueError, not silent crash."""
    from signals import SignalHandler

    handler = SignalHandler.__new__(SignalHandler)
    handler.projection_params = {}
    with pytest.raises(ValueError, match="Custom CRS 解析失败"):
        handler.get_crs_definition("WGS84", "Custom CRS", {"crs_string": "EPSG:999999"})


def test_signalhandler_init_appends_custom_crs_to_both_combos(mainwindow):
    """Regression: SignalHandler.__init__ must add "Custom CRS" to comboBox_5/-6.
    Without it, the user can pick "Custom CRS" in the dialog but the main-window
    projection dropdown still has only 4 entries, breaking the routing."""
    ui = mainwindow.ui
    assert "Custom CRS" in [ui.comboBox_5.itemText(i) for i in range(ui.comboBox_5.count())]
    assert "Custom CRS" in [ui.comboBox_6.itemText(i) for i in range(ui.comboBox_6.count())]


def test_projection_dialog_default_custom_crs_is_epsg_4326():
    """Regression: ProjectionDialog defaults Custom CRS to EPSG:4326 so a fresh
    install (no projection_settings.json) does not crash on the first conversion
    with an empty crs_string fail-fast ValueError."""
    from signals import ProjectionDialog

    assert ProjectionDialog._DEFAULT_PROJECTION_DATA.get("Custom CRS", {}).get("crs_string") == "EPSG:4326"


def test_geodetic_to_web_mercator_via_custom_crs_yields_real_projected_xy(mainwindow):
    """End-to-end: pick Custom CRS = EPSG:3857 as target, feed Beijing geodetic,
    click convert; the resulting plane (x, y) must be a real Web Mercator
    coordinate in the ~12e6 / ~4.8e6 million-metre range — NOT the (116.4, 39.9)
    raw identity that the silent-CRS-equivalence bug class would have produced."""
    win = mainwindow
    ui = win.ui
    sig = win.signals

    sig.projection_params = {
        "Gauss-Krüger-3": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "Gauss-Krüger-6": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "UTM": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "EPSG 3857": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "Custom CRS": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": "EPSG:3857"},
    }

    ui.stackedWidget_1.setCurrentIndex(1)  # geodetic
    ui.stackedWidget_2.setCurrentIndex(2)  # plane

    _set_combo(ui.comboBox_3, "WGS84")
    _set_combo(ui.comboBox_4, "WGS84")
    _set_combo(ui.comboBox_5, "Gauss-Krüger-3")  # source projection irrelevant for geodetic kind
    _set_combo(ui.comboBox_6, "Custom CRS")  # target projection -> Custom CRS

    ui.lineEdit_6.setText("39:54:0N")
    ui.lineEdit_7.setText("116:24:0E")
    ui.lineEdit_8.setText("50")

    ui.pushButton.click()

    out_x = float(ui.lineEdit_18.text())
    out_y = float(ui.lineEdit_19.text())

    # Web Mercator for ~116.4E / ~39.9N is around (12.96e6, 4.86e6) metres.
    assert 12_000_000 < out_x < 14_000_000, out_x
    assert 4_000_000 < out_y < 6_000_000, out_y
    # Identity-bug regression guard
    assert (out_x, out_y) != (116.4, 39.9)
