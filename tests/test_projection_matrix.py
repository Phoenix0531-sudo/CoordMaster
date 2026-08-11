"""Cross-pipeline smoke matrix: every conversion method × every supported
projection, checked against pyproj's own Transformer as oracle (NOT against
my own geometric intuition — which misjudged ECEF→plane in an earlier pass).

For each method we use a deterministic mid-latitude point and:
  * compare to the equivalent pyproj chain (oracle), tolerance 1m where the
    transform preserves geometry, or assert the result is in a valid CRS
    envelope where the transform is by-design lossy (2D↔3D dropping height);
  * catch pyproj.CRSError / ValueError as a regression (a malformed PROJ string
    coming from get_crs_definition would surface here).

Symbols:
  WGS84 ellipsoid -> "+datum=WGS84"
  GK3   projection = "+proj=tmerc ... +lon_0=<cm> +x_0=500000"
  GK6   projection = "+proj=tmerc ... +lon_0=<cm> +x_0=500000"
  UTM           = "+proj=utm +zone=<z> +(north|south)"
  EPSG:3857     = Web Mercator
"""
import sys
from pathlib import Path

import pytest
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import CoordinateConverterCore  # noqa: E402

TOL_M = 1.0
ELLIPSOID = "WGS84"

# Build per-kind CRS via the production path get_crs_for_kind, so a regression
# in get_crs_definition / get_crs_for_kind surfaces here too.
def _geo_crs(ellipsoid=ELLIPSOID):
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)
    return sh.get_crs_for_kind(ellipsoid, "geodetic", "", {})


def _ecef_crs(ellipsoid=ELLIPSOID):
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)
    return sh.get_crs_for_kind(ellipsoid, "ecef", "", {})


def _plane_crs(projection, params, ellipsoid=ELLIPSOID):
    from signals import SignalHandler
    sh = SignalHandler.__new__(SignalHandler)
    return sh.get_crs_for_kind(ellipsoid, "plane", projection, params)

# Beijing-ish test point
REF_LAT, REF_LON, REF_H = 39.9, 116.4, 50.0

def _proj_crs(projection, params):
    return _plane_crs(projection, params)


# Projection matrix — (key, params)
PROJECTIONS = [
    ("Gauss-Krüger-3", {"zone": "25", "central_meridian": "75", "hemisphere": ""}),
    ("Gauss-Krüger-6", {"zone": "20", "central_meridian": "117", "hemisphere": ""}),
    ("UTM", {"zone": "50", "hemisphere": "northern", "central_meridian": ""}),
    ("UTM", {"zone": "50", "hemisphere": "southern", "central_meridian": ""}),
    ("EPSG 3857", {"zone": "", "central_meridian": "", "hemisphere": ""}),
]


@pytest.fixture
def core():
    return CoordinateConverterCore()


def _geodetic_ecef():
    return Transformer.from_crs("EPSG:4326", "EPSG:4978", always_xy=True
                               ).transform(REF_LON, REF_LAT, REF_H)


@pytest.mark.parametrize("projection,params", PROJECTIONS, ids=lambda v: str(v))
def test_geodetic_to_plane_matches_oracle(core, projection, params):
    crs = _plane_crs(projection, params)
    geo = _geo_crs()
    x, y = core.geodetic_to_plane(REF_LAT, REF_LON, geo, crs)
    orc_x, orc_y = Transformer.from_crs("EPSG:4326", crs, always_xy=True
                                        ).transform(REF_LON, REF_LAT)
    assert abs(x - orc_x) < TOL_M, (projection, x, orc_x)
    assert abs(y - orc_y) < TOL_M, (projection, y, orc_y)


@pytest.mark.parametrize("projection,params", PROJECTIONS, ids=lambda v: str(v))
def test_plane_to_geodetic_roundtrips(core, projection, params):
    """plane -> geodetic must invert geodetic -> plane on the SAME CRS.
    Round-trip within 1e-6 deg (~0.1 m at mid-lat)."""
    crs = _plane_crs(projection, params)
    geo = _geo_crs()
    px, py = core.geodetic_to_plane(REF_LAT, REF_LON, geo, crs)
    lat, lon = core.plane_to_geodetic(px, py, crs, geo)
    assert abs(lat - REF_LAT) < 1e-6, (projection, lat, REF_LAT)
    assert abs(lon - REF_LON) < 1e-6, (projection, lon, REF_LON)


@pytest.mark.parametrize("projection,params", PROJECTIONS, ids=lambda v: str(v))
def test_geodetic_to_ecef_matches_oracle(core, projection, params):
    src = _geo_crs()
    ecef = _ecef_crs()
    X, Y, Z = core.geodetic_to_ecef(REF_LAT, REF_LON, REF_H, src, ecef)
    # Oracle: geodetic->ECEF on WGS84 ellipsoid.
    # Oracle: geodetic->ECEF on WGS84 ellipsoid. We use EPSG:4978 directly
    # as the target datum here, because geodetic_to_ecef's target_crs
    # argument is the ECEF CRS. src is essentially just the ellipsoid spec.
    ox, oy, oz = Transformer.from_crs("EPSG:4326", "EPSG:4978", always_xy=True
                                      ).transform(REF_LON, REF_LAT, REF_H)
    assert abs(X - ox) < TOL_M, (projection, X, ox)
    assert abs(Y - oy) < TOL_M, (projection, Y, oy)
    assert abs(Z - oz) < TOL_M, (projection, Z, oz)


@pytest.mark.parametrize("projection,params", PROJECTIONS, ids=lambda v: str(v))
def test_ecef_to_geodetic_roundtrips(core, projection, params):
    src = _ecef_crs()
    geo = _geo_crs()
    X, Y, Z = _geodetic_ecef()
    lat, lon, h = core.ecef_to_geodetic(X, Y, Z, src, geo)
    assert abs(lat - REF_LAT) < 1e-6, (projection, lat, REF_LAT)
    assert abs(lon - REF_LON) < 1e-6, (projection, lon, REF_LON)
    # height should be preserved within 1m under WGS84 round-trip
    assert abs(h - REF_H) < TOL_M, (projection, h, REF_H)


@pytest.mark.parametrize("projection,params", PROJECTIONS, ids=lambda v: str(v))
def test_ecef_to_plane_matches_oracle(core, projection, params):
    crs = _plane_crs(projection, params)
    ecef = _ecef_crs()
    X, Y, Z = _geodetic_ecef()
    x, y = core.ecef_to_plane(X, Y, Z, ecef, crs)
    # Oracle: 4326 -> ECEF (with h) -> plane crs
    orc_x, orc_y, _ = Transformer.from_crs("EPSG:4978", crs, always_xy=True
                                            ).transform(X, Y, Z)
    assert abs(x - orc_x) < TOL_M, (projection, x, orc_x)
    assert abs(y - orc_y) < TOL_M, (projection, y, orc_y)


@pytest.mark.parametrize("projection,params", PROJECTIONS, ids=lambda v: str(v))
def test_plane_to_ecef_uses_passed_height(core, projection, params):
    """plane -> ECEF is by-design height-lossy via the plane layer; we
    verify the z (height) passed to the function is what lands in the
    recovered ECEF Z axis (regression for the earlier hb-0 hardcoding bug
    plus the y=0 ecef_to_plane bug). Within 1m in all three axes when source
    and target WGS84 ellipsoid datum chain round-trips cleanly."""
    crs = _plane_crs(projection, params)
    ecef = _ecef_crs()
    # Build a planar point from a known geodetic point
    px, py = Transformer.from_crs("EPSG:4326", crs, always_xy=True
                                  ).transform(REF_LON, REF_LAT)
    ox, oy, oz = Transformer.from_crs("EPSG:4326", "EPSG:4978", always_xy=True
                                      ).transform(REF_LON, REF_LAT, REF_H)
    rx, ry, rz = core.plane_to_ecef(px, py, REF_H, crs, ecef)
    assert abs(rx - ox) < TOL_M, (projection, "x", rx, ox)
    assert abs(ry - oy) < TOL_M, (projection, "y", ry, oy)
    assert abs(rz - oz) < TOL_M, (projection, "z", rz, oz)
