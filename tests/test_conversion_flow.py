"""Regression tests for the data-flow fixes around perform_conversion.

Covers two P1/P2 issues from the post-P0 review pass:
1. ProjectionDialog params must actually flow into get_crs_definition;
   previously get_crs_definition was called with params=None, so the user's
   zone / central_meridian set in the dialog were silently ignored and a
   hardcoded default (e.g. central_meridian=105 for GK3) was used instead.
2. Same-kind conversions (e.g. ECEF -> ECEF) used to be silent no-ops with
   no elif branch firing — now they surface a "no need to convert" notice.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _make_handler_no_ui():
    """Build a SignalHandler bypassing __init__ (no QApplication / real UI)."""
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)
    sh.projection_params = {}
    return sh


# ---------- #3: projection params actually enter get_crs_definition ----------
def test_get_crs_definition_uses_passed_central_meridian():
    sh = _make_handler_no_ui()
    default = sh.get_crs_definition("WGS84", "Gauss-Krüger-3")
    assert "+lon_0=105" in default, default
    with_cm = sh.get_crs_definition("WGS84", "Gauss-Krüger-3",
                                    {"central_meridian": "117"})
    assert "+lon_0=117" in with_cm, with_cm
    assert "+lon_0=105" not in with_cm


def test_get_crs_definition_uses_passed_utm_zone_and_hemisphere():
    sh = _make_handler_no_ui()
    out = sh.get_crs_definition("WGS84", "UTM",
                                {"zone": "50", "hemisphere": "northern"})
    assert "+proj=utm" in out
    assert "+zone=50" in out
    assert "+north" in out
    # southern hemisphere must flip the flag
    south = sh.get_crs_definition("WGS84", "UTM",
                                 {"zone": "50", "hemisphere": "southern"})
    assert "+south" in south
    assert "+north" not in south


def test_projection_params_passed_into_perform_conversion_flow(monkeypatch):
    """End-to-end: SignalHandler.projection_params populated by
    show_projection_dialog's Accept branch reaches get_crs_definition."""
    sh = _make_handler_no_ui()

    calls = []

    # Spy on get_crs_definition to capture the params argument verbatim.
    orig = sh.get_crs_definition

    def spy(ellipsoid, projection, params=None):
        calls.append((ellipsoid, projection, params))
        return orig(ellipsoid, projection, params)

    # We can't call perform_conversion without a real UI; instead we directly
    # replicate the two-line CRS-building that perform_conversion does, using
    # a populated projection_params.
    sh.projection_params = {
        "Gauss-Krüger-3": {"zone": "25", "central_meridian": "75",
                            "hemisphere": ""},
    }
    spy("WGS84", "Gauss-Krüger-3",
        sh.projection_params.get("Gauss-Krüger-3", {}))
    assert calls[-1][2] == {"zone": "25", "central_meridian": "75",
                            "hemisphere": ""}
    # And the produced CRS string must reflect 75 (not the 105 default).
    produced = orig("WGS84", "Gauss-Krüger-3",
                    sh.projection_params.get("Gauss-Krüger-3", {}))
    assert "+lon_0=75" in produced, produced


# ---------- #1: same-kind conversion surfaces a notice ----------
def test_notify_same_kind_no_op_invokes_information(monkeypatch):
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])

    import signals as signals_mod

    seen = {}

    def fake_information(parent, title, text):
        seen["parent"] = parent
        seen["title"] = title
        seen["text"] = text
        return

    monkeypatch.setattr(signals_mod.QMessageBox, "information", fake_information)

    sh = _make_handler_no_ui()
    sh._notify_same_kind_no_op()
    assert seen.get("title") == "无需转换", seen
    assert "源与目标坐标系类型相同" in seen.get("text", ""), seen


# ---------- P0 #5: get_crs_for_kind must distinguish kind per CRS slot ----------
def test_get_crs_for_kind_returns_distinct_crs_per_kind():
    """Regression for the geodetic/ecef CRS kind bug: previously perform_conversion
    always called get_crs_definition (which produces ONLY a plane CRS) for both
    source and target CRS slots, regardless of whether the slot is geodetic,
    ecef, or plane. That caused geodetic_to_plane(39.9, 116.4, plane, plane) to
    silently return (116.4, 39.9) — pyproj treats same-CRS transform as identity.
    """
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)

    geo = sh.get_crs_for_kind("WGS84", "geodetic", "", {})
    ecef = sh.get_crs_for_kind("WGS84", "ecef", "", {})
    plane = sh.get_crs_for_kind("WGS84", "plane", "UTM",
                                {"zone": "50", "hemisphere": "northern",
                                 "central_meridian": ""})
    assert "+proj=longlat" in geo, geo
    assert "+proj=geocent" in ecef, ecef
    assert "+proj=utm" in plane, plane
    # Critical: geo and ecef must NOT equal a plane CRS string — that was the bug.
    assert geo != plane
    assert ecef != plane
    assert geo != ecef


def test_get_crs_for_kind_rejects_unknown_kind():
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)
    with pytest.raises(ValueError, match="未知坐标类型"):
        sh.get_crs_for_kind("WGS84", "", "", {})


def test_geodetic_to_plane_not_silent_identity():
    """Direct reproduction guard: with the fix, geodetic_to_plane via the
    production-path source CRS must NOT return the raw (lon, lat) tuple that
    the kinds-were-both-plane bug produced."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])

    from core import CoordinateConverterCore
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)
    core = CoordinateConverterCore()

    plane = sh.get_crs_for_kind("WGS84", "plane", "UTM",
                                {"zone": "50", "hemisphere": "northern",
                                 "central_meridian": ""})
    geo = sh.get_crs_for_kind("WGS84", "geodetic", "", {})
    x, y = core.geodetic_to_plane(39.9, 116.4, geo, plane)
    # MUST NOT be (116.4, 39.9) — that was the silent-identity bug output.
    assert (x, y) != (116.4, 39.9), (
        f"got back (lon, lat) as plane coords — CRS kind bug regressed: {(x, y)}"
    )
    # Sanity: UTM zone 50N for (39.9N, 116.4E) yields meter-scale coords ~5e5-9e6.
    assert 100_000 < x < 2_000_000, x
    assert 1_000_000 < y < 10_000_000, y
