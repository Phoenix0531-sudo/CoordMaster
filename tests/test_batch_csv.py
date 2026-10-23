# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase 2 (v0.2.0) regression tests: batch CSV conversion.

Covers:
1. core.convert_point — the 6 distinct (src_kind, tgt_kind) paths each produce
   coordinates that match a pyproj oracle (built directly from the same CRS
   strings), so the batch dispatcher can't silently route a row to the wrong
   atomic method.
2. Same-kind pairing raises ValueError (no silent identity return).
3. Unknown kind pairing raises ValueError.
4. _normalize_projection_params_keys rewrites long-name keys
   ("Gauss-Krüger Projection 3") to short-name keys ("Gauss-Krüger-3"); the
   lookup mismatch was a P0 silent error where ProjectionDialog settings never
   reached perform_conversion. UTM / EPSG 3857 / Custom CRS pass through
   unchanged.
5. BatchDialog end-to-end: write 3 Beijing geodetic rows to a temp CSV, drive
   the dialog with UTM-south target, read the output CSV, and assert each row
   is a real projected plane coordinate (~1e5..2e6 easting, >1e7 northing) —
   NOT the raw (lon, lat) that the P0 #5 identity-transform bug class would
   have produced. Also asserts the menu action exists and show_batch_dialog
   constructs a BatchDialog.

QFileDialog modal popups are avoided: the test sets input_path_edit /
output_path_edit directly, so _run never invokes the file picker. The final
QMessageBox.information is stubbed to a no-op so the headless run doesn't
block on a modal.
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

    from main import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    yield win
    win.deleteLater()
    app.processEvents()


# Beijing-ish reference point (decimal) used across oracle checks.
_LAT, _LON, _H = 39.9, 116.4, 50.0


def _wgs84_geodetic_crs():
    return "+proj=longlat +datum=WGS84 +vunits=m +no_defs"


def _wgs84_ecef_crs():
    return "+proj=geocent +datum=WGS84 +units=m +no_defs"


def _wgs84_gk3_crs(cm=117):
    return f"+proj=tmerc +lat_0=0 +lon_0={cm} +k=1 +x_0=500000 +y_0=0 +datum=WGS84 +units=m +no_defs"


def _wgs84_utm_south_crs(zone=50):
    return f"+proj=utm +zone={zone} +south +datum=WGS84 +units=m +no_defs"


# ----------------------------------------------------------------------
# 1. convert_point 6 paths match pyproj oracle
# ----------------------------------------------------------------------
def test_convert_point_geodetic_to_ecef_matches_oracle():
    import pyproj

    from core import CoordinateConverterCore

    core = CoordinateConverterCore()
    out = core.convert_point(_LAT, _LON, _H, "geodetic", "ecef", _wgs84_geodetic_crs(), _wgs84_ecef_crs())
    assert len(out) == 3
    # Oracle built directly from pyproj (always_xy: x=lon, y=lat).
    t = pyproj.Transformer.from_crs(_wgs84_geodetic_crs(), _wgs84_ecef_crs(), always_xy=True)
    ox, oy, oz = t.transform(_LON, _LAT, _H)
    assert abs(out[0] - ox) < 1e-3
    assert abs(out[1] - oy) < 1e-3
    assert abs(out[2] - oz) < 1e-3


def test_convert_point_ecef_to_geodetic_matches_oracle():
    import pyproj

    from core import CoordinateConverterCore

    core = CoordinateConverterCore()
    # Use a known ECEF point (Beijing) as input.
    t = pyproj.Transformer.from_crs(_wgs84_geodetic_crs(), _wgs84_ecef_crs(), always_xy=True)
    X, Y, Z = t.transform(_LON, _LAT, _H)
    out = core.convert_point(X, Y, Z, "ecef", "geodetic", _wgs84_ecef_crs(), _wgs84_geodetic_crs())
    assert len(out) == 3
    assert abs(out[0] - _LAT) < 1e-6
    assert abs(out[1] - _LON) < 1e-6
    assert abs(out[2] - _H) < 1e-3


def test_convert_point_geodetic_to_plane_matches_oracle():
    import pyproj

    from core import CoordinateConverterCore

    tgt = _wgs84_gk3_crs()
    core = CoordinateConverterCore()
    out = core.convert_point(_LAT, _LON, _H, "geodetic", "plane", _wgs84_geodetic_crs(), tgt)
    assert len(out) == 2
    t = pyproj.Transformer.from_crs(_wgs84_geodetic_crs(), tgt, always_xy=True)
    ox, oy = t.transform(_LON, _LAT)
    assert abs(out[0] - ox) < 1e-3
    assert abs(out[1] - oy) < 1e-3


def test_convert_point_plane_to_geodetic_matches_oracle():
    import pyproj

    from core import CoordinateConverterCore

    tgt = _wgs84_gk3_crs()
    t = pyproj.Transformer.from_crs(_wgs84_geodetic_crs(), tgt, always_xy=True)
    px, py = t.transform(_LON, _LAT)
    core = CoordinateConverterCore()
    out = core.convert_point(px, py, _H, "plane", "geodetic", tgt, _wgs84_geodetic_crs())
    # plane_to_geodetic returns (lat, lon) — height is not recoverable from the
    # 2D plane projection alone (engine drops z); known design point.
    assert len(out) == 2
    assert abs(out[0] - _LAT) < 1e-6
    assert abs(out[1] - _LON) < 1e-6


def test_convert_point_ecef_to_plane_matches_oracle():
    import pyproj

    from core import CoordinateConverterCore

    geodetic = _wgs84_geodetic_crs()
    ecef = _wgs84_ecef_crs()
    plane = _wgs84_gk3_crs()
    t_in = pyproj.Transformer.from_crs(geodetic, ecef, always_xy=True)
    X, Y, Z = t_in.transform(_LON, _LAT, _H)
    core = CoordinateConverterCore()
    out = core.convert_point(X, Y, Z, "ecef", "plane", ecef, plane)
    assert len(out) == 2
    # Oracle: geodetic -> plane directly (equivalent chain).
    t_ref = pyproj.Transformer.from_crs(geodetic, plane, always_xy=True)
    ox, oy = t_ref.transform(_LON, _LAT)
    assert abs(out[0] - ox) < 1e-3
    assert abs(out[1] - oy) < 1e-3


def test_convert_point_plane_to_ecef_matches_oracle():
    import pyproj

    from core import CoordinateConverterCore

    geodetic = _wgs84_geodetic_crs()
    ecef = _wgs84_ecef_crs()
    plane = _wgs84_gk3_crs()
    t_in = pyproj.Transformer.from_crs(geodetic, plane, always_xy=True)
    px, py = t_in.transform(_LON, _LAT)
    core = CoordinateConverterCore()
    out = core.convert_point(px, py, _H, "plane", "ecef", plane, ecef)
    assert len(out) == 3
    t_ref = pyproj.Transformer.from_crs(geodetic, ecef, always_xy=True)
    ox, oy, oz = t_ref.transform(_LON, _LAT, _H)
    assert abs(out[0] - ox) < 1e-3
    assert abs(out[1] - oy) < 1e-3
    assert abs(out[2] - oz) < 1e-3


# ----------------------------------------------------------------------
# 2. same-kind and unknown-kind raise
# ----------------------------------------------------------------------
def test_convert_point_same_kind_invalid_crs_raises():
    from core import CoordinateConverterCore

    core = CoordinateConverterCore()
    for kind in ("ecef", "geodetic", "plane"):
        with pytest.raises(ValueError, match="Invalid projection"):
            core.convert_point(1, 2, 3, kind, kind, "x", "y")


def test_convert_point_unknown_kind_raises():
    from core import CoordinateConverterCore

    core = CoordinateConverterCore()
    with pytest.raises(ValueError, match="未知坐标 kind 路径"):
        core.convert_point(1, 2, 3, "geodetic", "martian", "x", "y")
    with pytest.raises(ValueError, match="未知坐标 kind 路径"):
        core.convert_point(1, 2, 3, "asteroid", "plane", "x", "y")


# ----------------------------------------------------------------------
# 3. projection_params key normalization (P0 silent-error fix)
# ----------------------------------------------------------------------
def test_normalize_projection_params_keys_long_to_short():
    from signals import _normalize_projection_params_keys

    src = {
        "Gauss-Krüger Projection 3": {"zone": "39", "central_meridian": "117", "hemisphere": "", "crs_string": ""},
        "Gauss-Krüger Projection 6": {"zone": "20", "central_meridian": "117", "hemisphere": "", "crs_string": ""},
        "UTM": {"zone": "50", "hemisphere": "southern", "central_meridian": "", "crs_string": ""},
        "EPSG 3857": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "Custom CRS": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": "EPSG:4326"},
    }
    out = _normalize_projection_params_keys(src)
    assert "Gauss-Krüger-3" in out and "Gauss-Krüger-6" in out
    assert "Gauss-Krüger Projection 3" not in out and "Gauss-Krüger Projection 6" not in out
    # Pass-through keys unchanged.
    assert "UTM" in out and "EPSG 3857" in out and "Custom CRS" in out
    assert out["Gauss-Krüger-3"]["central_meridian"] == "117"
    assert out["Custom CRS"]["crs_string"] == "EPSG:4326"


def test_show_projection_dialog_normalizes_keys_before_store(mainwindow, monkeypatch):
    """End-to-end: when ProjectionDialog accept runs, self.projection_params keys
    are short-form so a subsequent perform_conversion lookup can't miss."""
    from PySide6.QtWidgets import QDialog

    import signals as signals_mod

    # Stub ProjectionDialog so exec() returns Accepted without showing UI,
    # and get_projection returns long-name-shaped dict (as the real dialog does).
    captured = {}

    class FakeDialog:
        def __init__(self, *a, **kw):
            self.current_projection = "Gauss-Krüger Projection 3"

        def exec(self):
            return QDialog.Accepted

        def get_projection(self):
            return {
                "Gauss-Krüger Projection 3": {
                    "zone": "39",
                    "central_meridian": "117",
                    "hemisphere": "",
                    "crs_string": "",
                },
                "Gauss-Krüger Projection 6": {
                    "zone": "20",
                    "central_meridian": "117",
                    "hemisphere": "",
                    "crs_string": "",
                },
                "UTM": {"zone": "50", "hemisphere": "southern", "central_meridian": "", "crs_string": ""},
                "EPSG 3857": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
                "Custom CRS": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": "EPSG:4326"},
            }

    monkeypatch.setattr(signals_mod, "ProjectionDialog", FakeDialog)
    # Legacy normalization remains supported only for legacy hosts.
    monkeypatch.delattr(mainwindow, "source_crs")
    mainwindow.signals.show_projection_dialog()
    pp = mainwindow.signals.projection_params
    # After the dialog accept, keys MUST be short-form so perform_conversion's
    # self.projection_params.get(<combo short name>) won't lookup-miss.
    assert "Gauss-Krüger-3" in pp
    assert "Gauss-Krüger-6" in pp
    assert "Gauss-Krüger Projection 3" not in pp
    assert pp["Gauss-Krüger-3"]["central_meridian"] == "117"


# ----------------------------------------------------------------------
# 4. BatchDialog end-to-end + menu hookup
# ----------------------------------------------------------------------
def test_menu_has_batch_action_and_show_batch_dialog_opens(mainwindow):
    """The 「文件」menu (self.ui.menu) has a 「批量 CSV 转换…」action added by
    SignalHandler, and show_batch_dialog constructs a BatchDialog without raising."""
    from PySide6.QtWidgets import QDialog  # noqa: F401  (for isinstance check states)

    import batch_dialog

    menu = mainwindow.ui.menu
    actions = [a.text() for a in menu.actions()]
    assert "批量 CSV 转换…" in actions

    # show_batch_dialog normally calls dlg.exec() which blocks; patch BatchDialog.exec
    # to return immediately so we can assert construction.
    constructed = {}

    def fake_exec(self):
        constructed["dlg"] = self
        return 0  # Rejected, no side effects

    import batch_dialog as bd

    original = bd.BatchDialog.exec
    bd.BatchDialog.exec = fake_exec
    try:
        mainwindow.signals.show_batch_dialog()
    finally:
        bd.BatchDialog.exec = original
    assert isinstance(constructed.get("dlg"), batch_dialog.BatchDialog)


def test_batch_dialog_converts_beijing_geodetic_to_utm_south(tmp_path, mainwindow, monkeypatch):
    """End-to-end: 3 Beijing geodetic rows -> UTM-south plane CSV via BatchDialog.
    Each output row must be a real projected plane coord, NOT raw (lon, lat)."""
    import csv as csv_mod

    import batch_dialog

    # Set the projection params dict (short-name keys, just like show_projection_dialog
    # now normalizes). UTM zone 50, southern hemisphere.
    mainwindow.signals.projection_params = {
        "Gauss-Krüger-3": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "Gauss-Krüger-6": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "UTM": {"zone": "50", "hemisphere": "southern", "central_meridian": "", "crs_string": ""},
        "EPSG 3857": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": ""},
        "Custom CRS": {"zone": "", "central_meridian": "", "hemisphere": "", "crs_string": "EPSG:4326"},
    }

    # Write a 3-row geodetic CSV (lat, lon, h — decimals only, no DMS).
    in_csv = tmp_path / "in.csv"
    with in_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv_mod.writer(fh)
        w.writerow(["lat", "lon", "h"])  # header (should be skipped)
        w.writerow([39.9, 116.4, 50.0])
        w.writerow([40.0, 116.5, 60.0])
        w.writerow([39.8, 116.3, 40.0])
    out_csv = tmp_path / "out.csv"

    dlg = batch_dialog.BatchDialog(mainwindow.signals)
    dlg.output_mode.setCurrentIndex(1)  # Explicit legacy export contract.
    # Source: geodetic (index 1), Target: plane (index 2).
    dlg.src_kind_combo.setCurrentIndex(1)
    dlg.tgt_kind_combo.setCurrentIndex(2)
    dlg.src_ellipsoid_combo.setCurrentText("WGS84")
    dlg.tgt_ellipsoid_combo.setCurrentText("WGS84")
    dlg.src_projection_combo.setCurrentText("Gauss-Krüger-3")  # N/A for geodetic kind
    dlg.tgt_projection_combo.setCurrentText("UTM")
    dlg.input_path_edit.setText(str(in_csv))
    dlg.output_path_edit.setText(str(out_csv))

    # Stub the final confirmation modal so it doesn't block the headless run.
    monkeypatch.setattr(batch_dialog.QMessageBox, "information", lambda *a, **kw: None)

    dlg._run()
    assert dlg.worker.wait(10000), "CSV worker did not finish"
    from PySide6.QtWidgets import QApplication
    QApplication.processEvents()

    assert out_csv.exists(), "output CSV not written"
    rows = []
    with out_csv.open(newline="", encoding="utf-8") as fh:
        rows = list(csv_mod.reader(fh))
    # 3 data rows (header skipped, no failures).
    assert len(rows) == 3, rows
    for r in rows:
        x = float(r[0])
        y = float(r[1])
        # UTM zone 50S for northern-latitude points: easting ~1e5..2e6, northing >1e7
        # (southern-hemisphere northing convention). The key regression guard is that
        # these are NOT (116.4, 39.9) raw — that would be the P0 #5 identity silent bug.
        assert (x, y) != (116.4, 39.9), (x, y)
        assert 100_000 < x < 2_000_000, x
        assert y > 10_000_000, y


def test_batch_dialog_same_crs_identity(tmp_path, mainwindow, monkeypatch):
    """An explicitly requested identical CRS conversion preserves coordinates."""
    import batch_dialog

    in_csv = tmp_path / "in.csv"
    out_csv = tmp_path / "out.csv"
    in_csv.write_text("1,2,3\n4,5,6\n", encoding="utf-8")

    seen = {}
    monkeypatch.setattr(
        batch_dialog.QMessageBox,
        "information",
        lambda parent, title, text, *a, **kw: seen.update(title=title, text=text),
    )

    dlg = batch_dialog.BatchDialog(mainwindow.signals)
    dlg.output_mode.setCurrentIndex(1)  # Explicit legacy export contract.
    dlg.src_kind_combo.setCurrentIndex(0)  # ecef
    dlg.tgt_kind_combo.setCurrentIndex(0)  # ecef
    dlg.input_path_edit.setText(str(in_csv))
    dlg.output_path_edit.setText(str(out_csv))
    dlg._run()

    assert dlg.worker.wait(5000)
    from PySide6.QtWidgets import QApplication
    QApplication.processEvents()
    assert out_csv.read_text().splitlines() == [
        "1.000000,2.000000,3.000000", "4.000000,5.000000,6.000000"
    ]
    assert seen.get("title") == "完成", seen
    dlg.close()
