# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""全 6 条 cross-kind 转换路径 + 6 个切页 slot 端到端回归（覆盖率补强 C）。

通过 SignalHandler 走 perform_conversion 全路径（不是单测 core），覆盖 GUI
分支 + display_ecef/display_geodetic + get_crs_for_kind 路由。所有路径用
WGS84 北京点 oracle：(39.9N, 116.4E, h=50) ↔ ECEF (-2178657.083, 4388876.234,
4069505.748)，Web Mercator (EPSG 3857) (12957588.728, 4851421.175)。
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture
def app_and_window():
    from PySide6.QtWidgets import QApplication

    from main import MainWindow

    app = QApplication.instance() or QApplication([])
    win = MainWindow()
    yield win
    win.deleteLater()
    app.processEvents()


ECEF_X, ECEF_Y, ECEF_Z = -2178657.083, 4388876.234, 4069505.748
MERC_X, MERC_Y = 12957588.728, 4851421.175
LAT_DMS = "39:54:0N"
LON_DMS = "116:24:0E"


def _nav_slots(win, src_idx, tgt_idx):
    """用 6 个 on_*_clicked slot 切换源/目标页（顺带覆盖 slot 实现）。"""
    slot_src = {
        0: win.signals.on_choose_origin_ECEF_clicked,
        1: win.signals.on_GCS_1_clicked,
        2: win.signals.on_choose_origin_PCS_clicked,
    }[src_idx]
    slot_tgt = {
        0: win.signals.on_choose_target_ECEF_clicked,
        1: win.signals.on_GCS_2_clicked,
        2: win.signals.on_choose_target_PCS_clicked,
    }[tgt_idx]
    slot_src()
    slot_tgt()
    assert win.ui.stackedWidget_1.currentIndex() == src_idx
    assert win.ui.stackedWidget_2.currentIndex() == tgt_idx


def _set_ellipsoids(win, ellipsoid="WGS84"):
    win.ui.comboBox_3.setCurrentText(ellipsoid)
    win.ui.comboBox_4.setCurrentText(ellipsoid)


def test_geodetic_to_ecef_via_perform(app_and_window):
    win = app_and_window
    _nav_slots(win, 1, 0)
    win.ui.lineEdit_6.setText(LAT_DMS)
    win.ui.lineEdit_7.setText(LON_DMS)
    win.ui.lineEdit_8.setText("50")
    win.signals.perform_conversion()
    assert abs(float(win.ui.lineEdit_12.text()) - ECEF_X) < 1.0
    assert abs(float(win.ui.lineEdit_13.text()) - ECEF_Y) < 1.0
    assert abs(float(win.ui.lineEdit_14.text()) - ECEF_Z) < 1.0


def test_geodetic_to_plane_mercator_via_perform(app_and_window):
    win = app_and_window
    _nav_slots(win, 1, 2)
    win.ui.comboBox_6.setCurrentText("EPSG 3857")
    win.ui.lineEdit_6.setText(LAT_DMS)
    win.ui.lineEdit_7.setText(LON_DMS)
    win.ui.lineEdit_8.setText("50")
    win.signals.perform_conversion()
    xp = float(win.ui.lineEdit_18.text())
    yp = float(win.ui.lineEdit_19.text())
    assert abs(xp - MERC_X) < 1.0, xp
    assert abs(yp - MERC_Y) < 1.0, yp


def test_ecef_to_geodetic_via_perform(app_and_window):
    win = app_and_window
    _nav_slots(win, 0, 1)
    win.ui.lineEdit.setText(str(ECEF_X))
    win.ui.lineEdit_4.setText(str(ECEF_Y))
    win.ui.lineEdit_5.setText(str(ECEF_Z))
    win.signals.perform_conversion()
    # DMS 输出：纬度含 "39°54"，经度含 "116°24"
    assert "39°54" in win.ui.lineEdit_15.text(), win.ui.lineEdit_15.text()
    assert "116°24" in win.ui.lineEdit_16.text(), win.ui.lineEdit_16.text()
    assert abs(float(win.ui.lineEdit_17.text()) - 50.0) < 1e-2


def test_ecef_to_plane_mercator_via_perform(app_and_window):
    win = app_and_window
    _nav_slots(win, 0, 2)
    win.ui.comboBox_6.setCurrentText("EPSG 3857")
    win.ui.lineEdit.setText(str(ECEF_X))
    win.ui.lineEdit_4.setText(str(ECEF_Y))
    win.ui.lineEdit_5.setText(str(ECEF_Z))
    win.signals.perform_conversion()
    xp = float(win.ui.lineEdit_18.text())
    yp = float(win.ui.lineEdit_19.text())
    assert abs(xp - MERC_X) < 1.0
    assert abs(yp - MERC_Y) < 1.0


def test_plane_to_ecef_via_perform(app_and_window):
    win = app_and_window
    _nav_slots(win, 2, 0)
    win.ui.comboBox_5.setCurrentText("EPSG 3857")
    win.ui.lineEdit_9.setText(str(MERC_X))
    win.ui.lineEdit_10.setText(str(MERC_Y))
    win.ui.lineEdit_11.setText("50")
    win.signals.perform_conversion()
    assert abs(float(win.ui.lineEdit_12.text()) - ECEF_X) < 5.0
    assert abs(float(win.ui.lineEdit_13.text()) - ECEF_Y) < 5.0
    assert abs(float(win.ui.lineEdit_14.text()) - ECEF_Z) < 5.0


def test_plane_to_geodetic_via_perform(app_and_window):
    win = app_and_window
    _nav_slots(win, 2, 1)
    win.ui.comboBox_5.setCurrentText("EPSG 3857")
    win.ui.lineEdit_9.setText(str(MERC_X))
    win.ui.lineEdit_10.setText(str(MERC_Y))
    win.ui.lineEdit_11.setText("50")
    win.signals.perform_conversion()
    assert "39°54" in win.ui.lineEdit_15.text(), win.ui.lineEdit_15.text()
    assert "116°24" in win.ui.lineEdit_16.text(), win.ui.lineEdit_16.text()
    assert abs(float(win.ui.lineEdit_17.text()) - 50.0) < 1e-2
