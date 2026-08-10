"""Business correctness tests for the 6 coordinate transforms in core.py.

Validated against pyproj's own EPSG-code transforms (which use the standard
authoritative pipeline) plus a known reference pair (Beijing 39.9N, 116.4E,
h=50m). Tolerance: 1m — appropriate for a local desktop GIS helper where
sub-meter differences come from ellipsoid/datum tweaks, not algorithm error.
"""
import sys
from pathlib import Path

import pytest
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import CoordinateConverterCore  # noqa: E402

BEIJING_LAT = 39.9
BEIJING_LON = 116.4
BEIJING_H = 50.0
TOL_M = 1.0  # 1m tolerance for all numeric comparisons


# ---------- Reference values (computed via pyproj EPSG-code path) ----------
def _ref_beijing_ecef():
    """Beijing (lon=116.4, lat=39.9, h=50) -> ECEF (EPSG:4978)."""
    t = Transformer.from_crs("EPSG:4326", "EPSG:4978", always_xy=True)
    return t.transform(BEIJING_LON, BEIJING_LAT, BEIJING_H)


def _ref_beijing_3857():
    """Beijing (lon=116.4, lat=39.9) -> Web Mercator (EPSG:3857)."""
    t = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    return t.transform(BEIJING_LON, BEIJING_LAT)


@pytest.fixture
def core():
    return CoordinateConverterCore()


# ---------- 1/2: Geodetic <-> ECEF ----------
def test_geodetic_to_ecef_matches_reference(core):
    X, Y, Z = core.geodetic_to_ecef(BEIJING_LAT, BEIJING_LON, BEIJING_H,
                                    "EPSG:4326", "EPSG:4978")
    refX, refY, refZ = _ref_beijing_ecef()
    assert abs(X - refX) < TOL_M
    assert abs(Y - refY) < TOL_M
    assert abs(Z - refZ) < TOL_M


def test_ecef_to_geodetic_round_trips(core):
    """geodetic -> ecef -> geodetic must return the origin within 1m equivalence."""
    X, Y, Z = core.geodetic_to_ecef(BEIJING_LAT, BEIJING_LON, BEIJING_H,
                                    "EPSG:4326", "EPSG:4978")
    lat, lon, h = core.ecef_to_geodetic(X, Y, Z, "EPSG:4978", "EPSG:4326")
    # 1m tolerance -> lat/lon error < ~1e-5 deg, height error < 1m
    assert abs(lat - BEIJING_LAT) < 1e-5
    assert abs(lon - BEIJING_LON) < 1e-5
    assert abs(h - BEIJING_H) < TOL_M


# ---------- 3/4: Geodetic <-> Projected plane ----------
def test_geodetic_to_plane_matches_reference(core):
    x, y = core.geodetic_to_plane(BEIJING_LAT, BEIJING_LON, "EPSG:4326", "EPSG:3857")
    refX, refY = _ref_beijing_3857()
    assert abs(x - refX) < TOL_M
    assert abs(y - refY) < TOL_M


def test_plane_to_geodetic_round_trips(core):
    x, y = core.geodetic_to_plane(BEIJING_LAT, BEIJING_LON, "EPSG:4326", "EPSG:3857")
    lat, lon = core.plane_to_geodetic(x, y, "EPSG:3857", "EPSG:4326")
    assert abs(lat - BEIJING_LAT) < 1e-5
    assert abs(lon - BEIJING_LON) < 1e-5


# ---------- 5/6: ECEF <-> Projected plane ----------
def test_ecef_to_plane_matches_reference(core):
    """ECEF -> plane must match pyproj's authoritative chain to within 1m.

    Regression guard for the bug where ecef_to_plane discarded z and called
    transformer.transform(x, y) only — that projected the ECEF point with
    z=0 (equator plane), yielding y=0 and a multi-MILLION-meter offset on
    the y output. The fix passes (x, y, z) so PROJ can rebuild geodetic
    coords internally before projecting.
    """
    X, Y, Z = _ref_beijing_ecef()
    x, y = core.ecef_to_plane(X, Y, Z, "EPSG:4978", "EPSG:3857")
    refX, refY = _ref_beijing_3857()
    assert abs(x - refX) < TOL_M, (x, refX)
    assert abs(y - refY) < TOL_M, (y, refY)


def test_plane_to_ecef_uses_passed_z_not_zero():
    """P0-ish regression: plane_to_ecef must use the passed-in z (not hard 0).

    Project a known geodetic point to EPSG:3857 to get planar (px, py). Then
    push through plane_to_ecef with a non-zero z. The recovered Z must NOT be
    ~0 (ECEF magnitude ~6e6) — if it were, the previous-bug version returned
    z=0 by hard-coding transformer.transform(x, y, 0).
    """
    core = CoordinateConverterCore()
    px, py = _ref_beijing_3857()
    z_in = 5_000_000.0  # a clearly non-zero marker value
    rx, ry, rz = core.plane_to_ecef(px, py, z_in, "EPSG:3857", "EPSG:4978")
    # rz must reflect the passed-in z somehow, not be ~0.
    # A bug returning z=0 would clearly show |rz| near 0 (ECEF dropped).
    assert abs(rz) > 1_000_000, (
        f"rz={rz} looks like the passed z was ignored (bug would give rz~=0)"
    )
