# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""End-to-end Qt click test: instantiate the real MainWindow, simulate a
geodetic -> UTM(south) conversion through the actual UI the user sees, and
verify the displayed output is a *real* UTM plane coordinate — NOT the raw
(lat, lon) input that the P0 #5 kind-confusion bug silently produced when
the source CRS slot was filled with a plane CRS string.

We bypass the modal ProjectionDialog (it blocks the event loop) by setting
SignalHandler.projection_params directly — this is exactly what the dialog's
Accept branch does.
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


@pytest.fixture
def mainwindow():
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from main import MainWindow

    win = MainWindow()
    # Don't show(); we don't need a visible window for click-driven tests.
    yield win
    win.deleteLater()
    app.processEvents()


def _set_combo(box, text):
    """Select the combo row whose display text equals `text`."""
    idx = box.findText(text)
    assert idx >= 0, f"combo has no item {text!r}; items={[box.itemText(i) for i in range(box.count())]}"
    box.setCurrentIndex(idx)


def test_geodetic_to_utm_south_shows_real_plane_coords(mainwindow):
    """Real click flow: pick geodetic input + UTM-south plane output, fill
    DMS coords, click pushButton, read lineEdit_18/19. The output MUST be
    a real UTM plane coord (~1e5..2e6 easting, ~1e6..1e7 northing), NOT the
    silent-identity output (116.4, 39.9) we saw before P0 #5."""
    win = mainwindow
    ui = win.ui
    # Current product path: source and target are selected by actual CRS,
    # not by the hidden legacy ellipsoid/projection combo boxes.
    win.source_crs = "EPSG:4326"
    win.target_crs = "EPSG:32750"  # UTM zone 50S
    win._sync_crs()

    # Beijing-ish geodetic input via DMS (39:54:0N, 116:24:0E, h=50 m).
    ui.lineEdit_6.setText("39:54:0N")
    ui.lineEdit_7.setText("116:24:0E")
    ui.lineEdit_8.setText("50")

    # Drive the pushButton click — this invokes perform_conversion.
    ui.pushButton.click()

    out_x = ui.lineEdit_18.text()
    out_y = ui.lineEdit_19.text()
    assert out_x, "no easting displayed"
    assert out_y, "no northing displayed"
    x = float(out_x)
    y = float(out_y)

    # Bug-regression assertion: the silent-identity bug returned (116.4, 39.9).
    assert (x, y) != (116.4, 39.9), (
        f"geodetic->plane returned raw (lon, lat) as plane coords — P0 #5 kind-confusion regression, got ({x}, {y})"
    )

    # UTM zone 50S for a *northern-latitude* point lands well above 10_000_000.
    # This proves both (a) the geodetic->plane pipeline really projects and
    # (b) the hemisphere flag in get_crs_definition routed to +south, not +north,
    # which is the regression guard for the older "northern->+south" name bug.
    assert 100_000 < x < 2_000_000, x
    assert y > 10_000_000, (
        f"UTM +south on northern-latitude point should give northing > 1e7, got {y}; "
        f"hemisphere flag may have routed to +north again"
    )


def test_identical_crs_conversion_returns_identity(mainwindow):
    """An explicitly selected identical CRS is a valid identity conversion."""
    win = mainwindow
    ui = win.ui
    win.source_crs = win.target_crs = "EPSG:4978"
    win._sync_crs()
    ui.lineEdit.setText("-2178657.0")
    ui.lineEdit_4.setText("4388876.0")
    ui.lineEdit_5.setText("4069505.0")
    ui.pushButton.click()
    assert [float(ui.lineEdit_12.text()), float(ui.lineEdit_13.text()), float(ui.lineEdit_14.text())] == [
        -2178657.0, 4388876.0, 4069505.0,
    ]
    assert ui.copyResult.isEnabled()
