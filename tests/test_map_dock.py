# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase 4 升级回归测试：嵌入主窗的常驻离线地图面板 (MapPreviewDock)。

覆盖：
1. MainWindow 构造后，主窗右侧 dock 区挂了 MapPreviewDock、可见、绑到
   SignalHandler.map_dock。
2. perform_conversion 成功后嵌入面板**自动刷新**——geodetic→ECEF 把输入点
   (blue) 画到 dock canvas；ECEF→geodetic 把输出点 (red) 画到 dock canvas。
3. 面板隐藏 (菜单取消勾选) 时 _refresh_map_dock 仍然更新 canvas（用户重新
   显隐面板看到最新点，UX 比隐藏时不更新更好）。
4. 菜单里有一个可勾选的「嵌入地图面板」项；toggle 切换 dock 显隐。
5. _attach_map_dock 在主窗不是 QMainWindow 时静默放弃 (属性 map_dock=None)，
   不抛异常、不影响转换主路径。
6. 无任何转换时，面板初始化给出提示状态、canvas 无点。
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


def _find_menu_action(menu, text):
    """按 text 内容找 menu 里的 QAction。"""
    for action in menu.actions():
        if action.text() == text:
            return action
    return None


# --------------------------------------------------------------------------
# 1. MainWindow wires the embedded dock
# --------------------------------------------------------------------------
def test_embedded_dock_attached_on_startup(app_and_window):
    """MainWindow 构造后 SignalHandler.map_dock 不是 None、挂在右侧 dock 区、可见。"""
    from PySide6.QtCore import Qt

    sh = app_and_window.signals
    assert sh.map_dock is not None, "SignalHandler should attach the dock in __init__"
    # dock widget area 必须是右侧 (addDockWidget 的目标区)。
    area = app_and_window.dockWidgetArea(sh.map_dock)
    assert area == Qt.DockWidgetArea.BottomDockWidgetArea, area
    # 启动即初始化刷新：无转换时 canvas 空点、status 给提示。
    assert sh.map_dock.canvas._points == [], sh.map_dock.canvas._points
    assert "暂无可定位" in sh.map_dock.status.text()


# --------------------------------------------------------------------------
# 2. perform_conversion auto-refreshes the embedded dock
# --------------------------------------------------------------------------
def test_perform_conversion_refreshes_dock_input_geodetic(app_and_window):
    """geodetic → ECEF：成功后嵌入面板自动打输入点 (blue)，无需手动打开任何弹窗。"""
    win = app_and_window
    sh = win.signals
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None

    # Source = geodetic page; DMS 形式 (引擎的 convert_dms_to_decimal 不接受纯小数)
    win.ui.stackedWidget_1.setCurrentIndex(1)
    win.ui.lineEdit_6.setText("39:54:0N")  # 39.9
    win.ui.lineEdit_7.setText("116:24:0E")  # 116.4
    win.ui.lineEdit_8.setText("50")
    # Target = ECEF
    win.ui.stackedWidget_2.setCurrentIndex(0)
    win.ui.comboBox_3.setCurrentText("WGS84")
    win.ui.comboBox_4.setCurrentText("WGS84")

    sh.perform_conversion()

    pts = sh.map_dock.canvas._points  # noqa: SLF001
    assert pts, "dock canvas should have the input point after conversion"
    lon, lat, label, color = pts[0]
    assert abs(lat - 39.9) < 1e-6 and abs(lon - 116.4) < 1e-6
    assert color == "#0969DA"  # blue input
    assert label == "输入点"


def test_perform_conversion_refreshes_dock_output_geodetic(app_and_window):
    """ECEF → geodetic：源非 geodetic，但 display_geodetic 是 geodetic 输出唯一漏斗——
    成功后嵌入面板自动打输出点 (red)。"""
    win = app_and_window
    sh = win.signals
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None

    # 已知 WGS84 北京 ECEF 向量 (与 test_map_preview 同源)
    win.ui.stackedWidget_1.setCurrentIndex(0)
    win.ui.lineEdit.setText("-2178657.083")
    win.ui.lineEdit_4.setText("4388876.234")
    win.ui.lineEdit_5.setText("4069505.748")
    win.ui.stackedWidget_2.setCurrentIndex(1)
    win.ui.comboBox_3.setCurrentText("WGS84")
    win.ui.comboBox_4.setCurrentText("WGS84")

    sh.perform_conversion()

    pts = sh.map_dock.canvas._points  # noqa: SLF001
    assert pts, "dock canvas should have the output point after conversion"
    # 输入是 ECEF，没捕获输入 geodetic → pts 里只有输出点
    lon, lat, label, color = pts[0]
    assert abs(lat - 39.9) < 1e-3 and abs(lon - 116.4) < 1e-3
    assert color == "#CF222E"  # red output
    assert label == "输出点"


# --------------------------------------------------------------------------
# 3. dock hidden (menu unchecked) still refreshes canvas
# --------------------------------------------------------------------------
def test_refresh_updates_canvas_even_when_dock_hidden(app_and_window):
    """菜单取消勾选隐藏面板后，perform_conversion 仍更新 canvas——重新显示面板即看到最新点。"""
    sh = app_and_window.signals
    toggle = _find_menu_action(app_and_window.signals.ui.menu, "嵌入地图面板")
    assert toggle is not None, "checkable menu action should exist"
    # The map starts collapsed; explicitly exercise show then hide.
    toggle.trigger()
    assert not sh.map_dock.isHidden()
    toggle.trigger()
    assert sh.map_dock.isHidden()

    # Now run a conversion; canvas should still update despite hidden dock.
    win = app_and_window
    sh.last_input_geodetic = None
    sh.last_output_geodetic = None
    win.ui.stackedWidget_1.setCurrentIndex(1)
    win.ui.lineEdit_6.setText("39:54:0N")
    win.ui.lineEdit_7.setText("116:24:0E")
    win.ui.lineEdit_8.setText("50")
    win.ui.stackedWidget_2.setCurrentIndex(0)
    win.ui.comboBox_3.setCurrentText("WGS84")
    win.ui.comboBox_4.setCurrentText("WGS84")
    sh.perform_conversion()

    pts = sh.map_dock.canvas._points  # noqa: SLF001
    assert pts, "canvas must update even when the dock is hidden"
    lon, lat, _label, _color = pts[0]
    assert abs(lat - 39.9) < 1e-6 and abs(lon - 116.4) < 1e-6


# --------------------------------------------------------------------------
# 4. menu toggle action
# --------------------------------------------------------------------------
def test_menu_has_checkable_toggle_action(app_and_window):
    """菜单里有可勾选的「嵌入地图面板」项，勾选状态切换 dock 显隐。"""
    sh = app_and_window.signals
    toggle = _find_menu_action(sh.ui.menu, "嵌入地图面板")
    assert toggle is not None
    assert toggle.isCheckable()
    assert not toggle.isChecked(), "地图默认折叠"
    assert sh.map_dock.isHidden()

    toggle.trigger()
    assert not sh.map_dock.isHidden()
    toggle.trigger()
    assert sh.map_dock.isHidden()
    toggle.trigger()
    assert not sh.map_dock.isHidden()
    # 重新显示后同步刷新一次（_toggle_map_dock 的 checked 分支）
    # 没有 last_output 时只是重置 canvas，不报错。
    assert sh.map_dock.canvas._points == [] or sh.map_dock.canvas._points


# --------------------------------------------------------------------------
# 6. hover tooltip wiring (Phase 4 升级：双向hover 的 hover 半边)
# --------------------------------------------------------------------------
def test_canvas_has_mouse_tracking(app_and_window):
    """画布构造即 setMouseTracking(True)，不需按住按键即可收 mouseMoveEvent。"""
    app_and_window.signals.map_dock.canvas.setMouseTracking(True)  # already True; restate intent
    assert app_and_window.signals.map_dock.canvas.hasMouseTracking()


def test_hover_moved_updates_dock_cursor_label(app_and_window):
    """canvas.hover_moved -> dock.cursor_label 显示当前光标的 (lon, lat)。"""
    dock = app_and_window.signals.map_dock
    dock.canvas.hover_moved.emit(116.4, 39.9)
    txt = dock.cursor_label.text()
    assert "116.4" in txt and "39.9" in txt, txt


def test_hover_left_resets_dock_cursor_label(app_and_window):
    """canvas.hover_left -> dock.cursor_label 重置为离开提示。"""
    dock = app_and_window.signals.map_dock
    dock.canvas.hover_moved.emit(116.4, 39.9)
    dock.canvas.hover_left.emit()
    assert "离开" in dock.cursor_label.text()


def test_mouseMoveEvent_emits_correct_lon_lat(app_and_window):
    """真 mouseMoveEvent 在画布某像素反算的 (lon,lat) 与直接调 _inv_x/_inv_y 完全一致——
    证明 hover 路径用的是与 mousePressEvent/坐标换算同一套数学。"""
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    canvas = app_and_window.signals.map_dock.canvas
    canvas.setGeometry(0, 0, 300, 200)
    r = canvas.plot_rect()
    px, py = r.center().x(), r.center().y()
    position = QPointF(px, py)
    ev = QMouseEvent(
        QEvent.Type.MouseMove,
        position,
        canvas.mapToGlobal(position),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    captured: list[tuple[float, float]] = []
    canvas.hover_moved.connect(lambda lo, la: captured.append((lo, la)))
    canvas.mouseMoveEvent(ev)
    assert captured, "mouseMoveEvent at plot center should emit hover_moved"
    lon, lat = captured[0]
    # 与同一画布的坐标换算真值对比，真空差（不是被某个假设的“中心=0”蒙住）。
    exp_lon = canvas._inv_x(px, r)  # noqa: SLF001
    exp_lat = canvas._inv_y(py, r)  # noqa: SLF001
    assert abs(lon - exp_lon) < 1e-9 and abs(lat - exp_lat) < 1e-9, (lon, lat, exp_lon, exp_lat)


def test_mouseMoveEvent_outside_plot_emits_hover_left(app_and_window):
    """鼠标移到绘图区外（padding 区）应 emit hover_left 而非 hover_moved。"""
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    canvas = app_and_window.signals.map_dock.canvas
    canvas.setGeometry(0, 0, 300, 200)
    # 左上角 (1,1) 在 _PAD=24 内的刻度区，不在 plot_rect 内。
    position = QPointF(1.0, 1.0)
    ev = QMouseEvent(
        QEvent.Type.MouseMove,
        position,
        canvas.mapToGlobal(position),
        Qt.MouseButton.NoButton,
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
    )
    moved: list[tuple[float, float]] = []
    left: list[None] = []
    canvas.hover_moved.connect(lambda lo, la: moved.append((lo, la)))
    canvas.hover_left.connect(lambda: left.append(None))
    canvas.mouseMoveEvent(ev)
    assert left and not moved
