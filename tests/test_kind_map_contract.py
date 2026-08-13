# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Maintenance contract for the stackedWidget page -> coordinate kind map.

P0 #5 was the silent-fall-through bug: perform_conversion used to call
get_crs_definition (only ever producing a plane CRS) for every slot, so
geodetic→plane returned raw (lon, lat). The fix routes an explicit kind
per stackedWidget page index. These tests lock the contract in three layers:

1. KIND_BY_STACK_INDEX is the single source of truth and covers exactly
   the three coordinate kinds the application knows.
2. _kind_for_stack_index fails FAST (ValueError) on unknown indices,
   never silently degrades to a default — that would re-open P0 #5.
3. KIND_BY_STACK_INDEX has exactly as many entries as each physical
   stackedWidget has pages (count). Adding a page in Qt Designer without
   extending the map would otherwise route the new page through KeyError
   at runtime — these tests force the developer to update both at once.
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from signals import KIND_BY_STACK_INDEX, _kind_for_stack_index  # noqa: E402


# ---------- 1. map completeness ----------
def test_kind_map_covers_exactly_three_known_kinds():
    assert set(KIND_BY_STACK_INDEX.values()) == {"ecef", "geodetic", "plane"}
    # Indices must be the contiguous 0..N-1 sequence (stackedWidget convention).
    assert set(KIND_BY_STACK_INDEX.keys()) == {0, 1, 2}


def test_kind_map_index_to_kind_is_injective():
    # No two pages may map to the same kind — that would silently misroute.
    kinds = list(KIND_BY_STACK_INDEX.values())
    assert len(kinds) == len(set(kinds)), "duplicate kinds across page indices"


# ---------- 2. fail-fast on unknown index ----------
@pytest.mark.parametrize("bad_index", [-1, 3, 99, None, "oops"])
def test_kind_for_stack_index_raises_on_unknown(bad_index):
    with pytest.raises(ValueError, match="未知 stackedWidget 页索引"):
        _kind_for_stack_index(bad_index)


@pytest.mark.parametrize("good_index,kind", [(0, "ecef"), (1, "geodetic"), (2, "plane")])
def test_kind_for_stack_index_resolves_known(good_index, kind):
    assert _kind_for_stack_index(good_index) == kind


# ---------- 3. alignment with the physical Qt stackedWidget page count ----------
# This is the maintenance contract: if Qt Designer adds a page to either
# stackedWidget, this test turns RED and forces the developer to extend
# KIND_BY_STACK_INDEX with the new kind. Without this test, an unextended
# map would let _kind_for_stack_index throw at runtime — still loud, but
# surfacing the failure at test time is strictly safer.
def test_kind_map_page_count_matches_physical_stacked_widgets():
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from main import MainWindow

    win = MainWindow()

    for widget_name in ("stackedWidget_1", "stackedWidget_2"):
        sw = getattr(win.ui, widget_name)
        assert sw.count() == len(KIND_BY_STACK_INDEX), (
            f"{widget_name}.count()={sw.count()} mismatched "
            f"len(KIND_BY_STACK_INDEX)={len(KIND_BY_STACK_INDEX)} — "
            f"pyproject/ui.ui page added without extending "
            f"signals.KIND_BY_STACK_INDEX"
        )

    win.deleteLater()
    app.processEvents()
