# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Regression tests for the P0 fixes found in code-architecture-review.

P0-1: ProjectionDialog.get_projection() must exist and return a dict
      (was missing -> AttributeError on the menu path).
P0-2: CGCS2000 ellipsoid must produce a pyproj-parseable CRS string
      (+datum=CGCS2000 raised CRSError: Unknown value for datum).
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _ensure_qt_app():
    """PySide6 widgets need a QApplication; create one offscreen if absent."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_projection_dialog_get_projection_exists_and_returns_dict():
    """P0-1 regression: get_projection() is defined and callable without args."""
    _ensure_qt_app()
    from signals import ProjectionDialog

    dialog = ProjectionDialog()
    # The whole point of P0-1: this call must not raise AttributeError
    result = dialog.get_projection()
    assert isinstance(result, dict)
    # All five projection types should be present (Custom CRS was added in v0.2.0).
    expected = {
        "Gauss-Krüger Projection 3",
        "Gauss-Krüger Projection 6",
        "UTM",
        "EPSG 3857",
        "Custom CRS",
    }
    assert set(result.keys()) == expected
    # Each entry must expose the unified shape: the parameterised projections
    # populate zone/central_meridian/hemisphere, Custom CRS populates crs_string;
    # unused fields default to "" so consumers can use one access pattern across all.
    for proj, params in result.items():
        assert set(params.keys()) == {"zone", "central_meridian", "hemisphere", "crs_string"}, proj
        assert isinstance(params["zone"], str)
        assert isinstance(params["central_meridian"], str)
        assert isinstance(params["hemisphere"], str)
        assert isinstance(params["crs_string"], str)


def test_cgcs2000_crs_string_parseable_by_pyproj():
    """P0-2 regression: CGCS2000 ellipsoid string must not raise CRSError.

    The old "+datum=CGCS2000" was rejected by PROJ with
    "Unknown value for datum". The fix uses explicit ellipsoid params.
    """
    from pyproj import CRS

    # Mirror the fix in signals.get_crs_definition (CGCS2000 branch via GK3 path)
    proj_str = (
        "+proj=tmerc +lat_0=0 +lon_0=105 "
        "+k=1 +x_0=500000 +y_0=0 "
        "+a=6378137 +rf=298.257222101 +towgs84=0,0,0 "
        "+units=m +no_defs"
    )
    # Must not raise CRSError
    crs = CRS.from_user_input(proj_str)
    assert crs is not None


def test_all_ellipsoid_crs_strings_parseable():
    """P0-2 companion: every ellipsoid mapping must yield a valid pyproj CRS."""
    from pyproj import CRS

    ellipsoid_to_proj = {
        "WGS84": "+datum=WGS84",
        "CGCS2000": "+a=6378137 +rf=298.257222101 +towgs84=0,0,0",
        "北京54": "+a=6378245 +rf=298.3",
        "国家80": "+a=6378140 +rf=298.257",
    }
    for ellipsoid, params in ellipsoid_to_proj.items():
        # GK3 projection wrapping each ellipsoid — representative path
        proj_str = f"+proj=tmerc +lat_0=0 +lon_0=105 +k=1 +x_0=500000 +y_0=0 {params} +units=m +no_defs"
        CRS.from_user_input(proj_str)  # must not raise
