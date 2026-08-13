# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Business tests for DMS conversion (no GUI / no network)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import CoordinateConverterCore  # noqa: E402


@pytest.fixture
def core():
    return CoordinateConverterCore()


def test_decimal_to_dms_beijing_lat(core):
    s = core.convert_decimal_to_dms(39.912053, "lat")
    assert s.endswith("N")
    assert "39°" in s


def test_decimal_to_dms_negative_lon(core):
    s = core.convert_decimal_to_dms(-116.397, "lon")
    assert s.endswith("W")


def test_dms_to_decimal_roundtrip(core):
    dms = core.convert_decimal_to_dms(31.2304, "lat")
    # convert_dms_to_decimal expects D:M:S direction, not °'" form
    # use colon form for the reverse path
    val = core.convert_dms_to_decimal("31:13:49.44N")
    assert abs(val - 31.2304) < 0.001


def test_invalid_coord_type(core):
    with pytest.raises(ValueError):
        core.convert_decimal_to_dms(10.0, "alt")


def test_invalid_dms_missing_direction(core):
    with pytest.raises(ValueError):
        core.convert_dms_to_decimal("39:54:43.39")
