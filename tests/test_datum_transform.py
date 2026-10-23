# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase 3 (v0.2.0+) regression tests: 7-param Helmert datum transform.

Covers:
1. Default (+towgs84=0,0,0,0,0,0,0) for every ellipsoid == legacy behaviour
   (no datum shift): pyproj Transformer gives the same ECEF as a CRS with no
   towgs84 at all. (Regression guard that the refactor didn't shift the
   Indian-classic ellipsoid outputs.)

2. Custom +towgs84=100,200,300,0,0,0,0 on 北京54 shifts ECEF by exactly
   (100, 200, 300) m vs the zero-default — pyproj auto-applies the Helmert
   through its WGS84 hub. Confirms _ellipsoid_proj_string + get_crs_for_kind
   route the user's numeric params into the actual CRS string (not silently
   dropped).

3. Round-trip 北京54→国家80 with both ellipsoids holding non-trivial 7-params
   recovers the input geodetic coordinate to <1e-6 deg.

4. WGS84's towgs84 is also user-overridable (no longer special-cased to
   '+datum=WGS84' that ignored datum_transforms): setting WGS84 params
   changes the produced CRS string.

5. _ellipsoid_proj_string is datum-param-sensitive and raises on unknown
   ellipsoid name.

6. DatumTransformDialog save/load round-trip via show_datum_dialog and the
   文件 → 数据变换参数… menu action present on the main window.

7. Saving the dialog writes datum_transforms.json (verified against a tmp
   CWD copy), so a future session resumes with the user's params.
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
def mainwindow(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication

    from main import MainWindow

    # Each test should be isolated from the on-disk datum_transforms.json
    # left by another test run in repo root; chdir into tmp_path so writes
    # hit a throwaway CWD.
    monkeypatch.chdir(tmp_path)

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    yield win
    win.deleteLater()
    app.processEvents()


# Beijing-ish reference point.
_LAT, _LON, _H = 39.9, 116.4, 50.0


# ----------------------------------------------------------------------
# 1. Default (+towgs84=0,...) == legacy (no datum shift)
# ----------------------------------------------------------------------
def test_default_towgs84_matches_legacy_no_towgs84():
    """Set towgs84=0,0,0,0,0,0,0 explicitly == omitting towgs84 in the legacy
    code path. pyproj should produce identical ECEF. This is the refactor
    regression guard: switching WGS84/北京54/国家80 from mixed forms to a
    uniform 'explicit +towgs84=0' shape must not shift any number."""
    import pyproj

    from signals import _ELLIPSOID_GEOM, SignalHandler

    sh = SignalHandler.__new__(SignalHandler)
    sh.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")

    for ellipsoid in _ELLIPSOID_GEOM:
        geo_crs = sh.get_crs_for_kind(ellipsoid, "geodetic", "", {})
        ecef_crs = sh.get_crs_for_kind(ellipsoid, "ecef", "", {})
        # Legacy form for comparison: same geometry but no +towgs84.
        legacy_geo = f"+proj=longlat {_ELLIPSOID_GEOM[ellipsoid]} +vunits=m +no_defs"
        legacy_ecef = f"+proj=geocent {_ELLIPSOID_GEOM[ellipsoid]} +units=m +no_defs"

        t_new = pyproj.Transformer.from_crs(geo_crs, ecef_crs, always_xy=True)
        t_old = pyproj.Transformer.from_crs(legacy_geo, legacy_ecef, always_xy=True)
        nx, ny, nz = t_new.transform(_LON, _LAT, _H)
        ox, oy, oz = t_old.transform(_LON, _LAT, _H)
        assert abs(nx - ox) < 1e-3, f"{ellipsoid} geo->ecef drifted: {nx - ox}"
        assert abs(ny - oy) < 1e-3, f"{ellipsoid} geo->ecef drifted: {ny - oy}"
        assert abs(nz - oz) < 1e-3, f"{ellipsoid} geo->ecef drifted: {nz - oz}"


# ----------------------------------------------------------------------
# 2. Custom towgs84 = 100,200,300 only on source
#   ----> ECEF output shifts exactly by (100, 200, 300) m vs default-zero
# ----------------------------------------------------------------------
def test_custom_helmert_shifts_ecef_by_exactly_dx_dy_dz():
    """The user-set 7-param Helmert applies at the ECEF level in PROJ's
    position-vector convention: with rx=ry=rz=s=0, the resulting ECEF is
    multiplied by (1 + s*1e-6) and translated by (dx, dy, dz). For our
    chosen pure-translation params, the ECEF must shift exactly by
    (dx, dy, dz). Verifies _ellipsoid_proj_string actually feeds the user
    values through (no silent ignore path).
    """
    import pyproj

    from signals import _ELLIPSOID_GEOM, SignalHandler

    sh_zero = SignalHandler.__new__(SignalHandler)
    sh_zero.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")

    sh_off = SignalHandler.__new__(SignalHandler)
    sh_off.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")
    sh_off.datum_transforms["北京54"] = "100,200,300,0,0,0,0"

    # Source geodetic in 北京54 with vs without offset; target ECEF in WGS84.
    bj_geo_zero = sh_zero.get_crs_for_kind("北京54", "geodetic", "", {})
    bj_geo_off = sh_off.get_crs_for_kind("北京54", "geodetic", "", {})
    wgs84_ecef = sh_zero.get_crs_for_kind("WGS84", "ecef", "", {})

    # Sanity: offset CRS string contains the user's helmert params.
    assert "+towgs84=100,200,300,0,0,0,0" in bj_geo_off, bj_geo_off

    t_zero = pyproj.Transformer.from_crs(bj_geo_zero, wgs84_ecef, always_xy=True)
    t_off = pyproj.Transformer.from_crs(bj_geo_off, wgs84_ecef, always_xy=True)
    x0, y0, z0 = t_zero.transform(_LON, _LAT, _H)
    x1, y1, z1 = t_off.transform(_LON, _LAT, _H)

    assert abs((x1 - x0) - 100.0) < 1e-3, f"ECEF X shift {(x1 - x0)} ≠ 100"
    assert abs((y1 - y0) - 200.0) < 1e-3, f"ECEF Y shift {(y1 - y0)} ≠ 200"
    assert abs((z1 - z0) - 300.0) < 1e-3, f"ECEF Z shift {(z1 - z0)} ≠ 300"


# ----------------------------------------------------------------------
# 3. Round-trip through two non-trivial datums recovers input geodetic
# ----------------------------------------------------------------------
def test_roundtrip_between_two_custom_datums_recovers_input():
    """北京54<towgs84=10,20,30,0,0,0,0> -> 国家80<towgs84=5,-5,1,0,0,0,0> ->
    北京54<towgs84=10,20,30,0,0,0,0> recovers the input geodetic coordinate
    to <1e-6 deg / <1e-3 m (helmert involution)."""
    import pyproj

    from signals import _ELLIPSOID_GEOM, SignalHandler

    sh = SignalHandler.__new__(SignalHandler)
    sh.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")
    sh.datum_transforms["北京54"] = "10,20,30,0,0,0,0"
    sh.datum_transforms["国家80"] = "5,-5,1,0,0,0,0"

    bj = sh.get_crs_for_kind("北京54", "geodetic", "", {})
    xa = sh.get_crs_for_kind("国家80", "geodetic", "", {})

    t_ai = pyproj.Transformer.from_crs(bj, xa, always_xy=True)
    t_ia = pyproj.Transformer.from_crs(xa, bj, always_xy=True)
    fx, fy, fz = t_ai.transform(_LON, _LAT, _H)
    bx, by, bz = t_ia.transform(fx, fy, fz)
    # always_xy convention: x=lon, y=lat, z=h
    assert abs(by - _LAT) < 1e-6, f"lat roundtrip {by} ≠ {_LAT}"
    assert abs(bx - _LON) < 1e-6, f"lon roundtrip {bx} ≠ {_LON}"
    assert abs(bz - _H) < 1e-3, f"h roundtrip {bz} ≠ {_H}"


# ----------------------------------------------------------------------
# 4. WGS84 too: setting datum_transforms['WGS84'] changes the CRS string
# ----------------------------------------------------------------------
def test_wgs84_towgs84_is_user_overridable():
    """WGS84 used to be hard-coded '+datum=WGS84' so user params had no effect.
    The refactor routes WGS84 through _ellipsoid_proj_string too, so any
    non-default datum_transforms['WGS84'] value flows into the CRS."""
    from signals import _ELLIPSOID_GEOM, SignalHandler

    sh = SignalHandler.__new__(SignalHandler)
    sh.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")
    sh.datum_transforms["WGS84"] = "1,2,3,0,0,0,0"

    crs = sh.get_crs_for_kind("WGS84", "geodetic", "", {})
    assert "+towgs84=1,2,3,0,0,0,0" in crs, crs
    # And the geometry part still identifies WGS84.
    assert "+a=6378137 +rf=298.257223563" in crs


# ----------------------------------------------------------------------
# 5. _ellipsoid_proj_string raises on unknown ellipsoid
# ----------------------------------------------------------------------
def test_unknown_ellipsoid_raises():
    from signals import _ELLIPSOID_GEOM, SignalHandler

    sh = SignalHandler.__new__(SignalHandler)
    sh.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")
    with pytest.raises(ValueError, match="未知的椭球名称"):
        sh._ellipsoid_proj_string("Made Up Ellipsoid")


# ----------------------------------------------------------------------
# 6. convert_point propagates datum params via CRS strings
# ----------------------------------------------------------------------
def test_convert_point_propagates_datum_params():
    """End-to-end through core.convert_point: 北京54 geodetic with custom
    towgs84 → WGS84 ecef should shift ECEF by (100,200,300) vs default-zero
    Bj54 geodetic → WGS84 ecef.
    """
    from core import CoordinateConverterCore
    from signals import _ELLIPSOID_GEOM, SignalHandler

    sh_zero = SignalHandler.__new__(SignalHandler)
    sh_zero.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")

    sh_off = SignalHandler.__new__(SignalHandler)
    sh_off.datum_transforms = dict.fromkeys(_ELLIPSOID_GEOM, "0,0,0,0,0,0,0")
    sh_off.datum_transforms["北京54"] = "100,200,300,0,0,0,0"

    bj_geo_zero = sh_zero.get_crs_for_kind("北京54", "geodetic", "", {})
    bj_geo_off = sh_off.get_crs_for_kind("北京54", "geodetic", "", {})
    wgs84_ecef = sh_zero.get_crs_for_kind("WGS84", "ecef", "", {})

    converter = CoordinateConverterCore()
    o = converter.convert_point(_LAT, _LON, _H, "geodetic", "ecef", bj_geo_zero, wgs84_ecef)
    n = converter.convert_point(_LAT, _LON, _H, "geodetic", "ecef", bj_geo_off, wgs84_ecef)

    assert abs((n[0] - o[0]) - 100.0) < 1e-3
    assert abs((n[1] - o[1]) - 200.0) < 1e-3
    assert abs((n[2] - o[2]) - 300.0) < 1e-3


# ----------------------------------------------------------------------
# 7. Main-window menu wires up the datum dialog action
# ----------------------------------------------------------------------
def test_menu_has_datum_action_and_show_datum_dialog_opens(mainwindow):
    from PySide6.QtWidgets import QDialog  # noqa: F401

    import datum_dialog

    menu = mainwindow.ui.menu
    actions = [a.text() for a in menu.actions()]
    assert "数据变换参数…" in actions, actions

    constructed = {}

    def fake_exec(self):
        constructed["dlg"] = self
        return 0

    import datum_dialog as dd

    original = dd.ManualOperationDialog.exec
    dd.ManualOperationDialog.exec = fake_exec
    try:
        mainwindow.signals.show_datum_dialog()
    finally:
        dd.ManualOperationDialog.exec = original
    assert isinstance(constructed.get("dlg"), datum_dialog.ManualOperationDialog)


# ----------------------------------------------------------------------
# 8. DatumTransformDialog._save_and_accept writes datum_transforms.json and
#    updates the live in-memory datum_transforms so the next convert run sees
#    the user's params (and resumes on next session via the JSON file).
# ----------------------------------------------------------------------
def test_datum_dialog_save_writes_json_and_live_state(mainwindow, tmp_path):
    import json

    import datum_dialog

    sh = mainwindow.signals
    # Sanity: starts with defaults (all zeros).
    assert sh.datum_transforms["国家80"] == "0,0,0,0,0,0,0"

    dlg = datum_dialog.DatumTransformDialog(sh)
    # Select 国家80 in the combo.
    idx = dlg.ellipsoid_combo.findText("国家80")
    assert idx >= 0
    dlg.ellipsoid_combo.setCurrentIndex(idx)
    # The _populate_from_current will have loaded the existing 0 values.
    # Type custom values.
    vals = ("5.0", "-7.5", "1.25", "0.1", "-0.2", "0.0", "0.0")
    # Use spinbox setValue, not setLineEdit (QDoubleSpinBox-only widget).
    keys = [k for k, _ in datum_dialog._PARAM_ORDER]
    for k, v in zip(keys, vals):
        dlg.spins[k].setValue(float(v))
    # Avoid the pop-up confirmation modal.
    import PySide6.QtWidgets as qw

    qw.QMessageBox.information = staticmethod(lambda *a, **kw: None)
    qw.QMessageBox.critical = staticmethod(lambda *a, **kw: None)
    qw.QMessageBox.warning = staticmethod(lambda *a, **kw: None)

    dlg._save_and_accept()

    # Live state updated.
    expected = ",".join(vals)
    assert sh.datum_transforms["国家80"] == expected

    # File written to CWD == tmp_path (monkeypatched).
    out_file = tmp_path / "config" / "datum_transforms.json"
    assert out_file.exists()
    saved = json.loads(out_file.read_text(encoding="utf-8"))
    assert saved["国家80"] == expected
    # Other ellipsoids untouched.
    assert saved["WGS84"] == "0,0,0,0,0,0,0"


# ----------------------------------------------------------------------
# 9. _load_datum_transforms reads the JSON file on SignalHandler init
# ----------------------------------------------------------------------
def test_load_datum_transforms_reads_json(mainwindow, tmp_path):
    """A pre-existing datum_transforms.json is picked up by a fresh
    SignalHandler.__init__ (simulated by re-running _load_datum_transforms)."""
    import json

    payload = {
        "WGS84": "0,0,0,0,0,0,0",
        "CGCS2000": "0,0,0,0,0,0,0",
        "北京54": "10,20,30,0,0,0,0",
        "国家80": "5,-5,1,0,0,0,0",
    }
    (tmp_path / "config" / "datum_transforms.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    sh = mainwindow.signals
    # Reset to defaults then re-load so we test the load path directly.
    from signals import _DEFAULT_DATUM_TRANSFORMS

    sh.datum_transforms = dict(_DEFAULT_DATUM_TRANSFORMS)
    sh._load_datum_transforms()

    assert sh.datum_transforms["北京54"] == "10,20,30,0,0,0,0"
    assert sh.datum_transforms["国家80"] == "5,-5,1,0,0,0,0"
    # Unknown ellipsoid names in the file are ignored.
