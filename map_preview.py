# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Offline coordinate preview using a docked QPainter graticule."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

# 离线世界地图渲染边界（度）。固定窗口更可测、布局更稳。
_LON_MIN, _LON_MAX = -180.0, 180.0
_LAT_MIN, _LAT_MAX = -90.0, 90.0
# 经纬网步长（度）——20° 一条线，世界地图画 9×18 格，密度适中。
_GRID_STEP = 20.0
# 画布内绘图区四周留的像素 padding（给经纬度刻度标签留位置）。
_PAD = 24


class _MapCanvas(QWidget):
    """QPainter 自绘经纬网 + 点。纯离线，无网络无字体外依赖。"""

    point_clicked = Signal(float, float)  # (lon_deg, lat_deg)
    # Phase 4 升级：鼠标 hover 时把当前像素反算的 (lon, lat) 发出去，补完
    # v0.2.0 承诺的「双向 hover 地图」里 hover 这半边（之前只有 click 反算填输入框）。
    hover_moved = Signal(float, float)  # (lon_deg, lat_deg) under cursor
    hover_left = Signal()  # 鼠标离开画布绘图区

    def __init__(self, parent=None, min_size=(480, 300)):
        super().__init__(parent)
        self.setMinimumSize(*min_size)
        # 开全局鼠标追踪：不需按住按键即收 mouseMoveEvent，hover 才能实时反算 lon/lat。
        self.setMouseTracking(True)
        # 点列表：每项 (lon_deg, lat_deg, label, color_name)
        self._points: list[tuple[float, float, str, str]] = []
        self._bg = QColor("#FBFCFD")
        self._grid_pen = QPen(QColor("#D0D7DE"), 1)
        self._axis_pen = QPen(QColor("#8C959F"), 1)
        self._label_font = QFont(self.font())
        QApplication.styleHints().colorSchemeChanged.connect(lambda _: self.update())

    # --- 公共 API ---------------------------------------------------------
    def set_points(self, points: list[tuple[float, float, str, str]]) -> None:
        self._points = list(points)
        self.update()

    def clear_points(self) -> None:
        self._points = []
        self.update()

    def visible_points(self) -> list[tuple[float, float, str, str]]:
        """返回落在世界范围内的点（裁掉超界点）。提取出来供测试直接断言，
        不需调 paintEvent/ 无需渲染（offscreen 渲染裸 top-level widget 会崩）。"""
        return [p for p in self._points if _LON_MIN <= p[0] <= _LON_MAX and _LAT_MIN <= p[1] <= _LAT_MAX]

    def display_points(self):
        """Merge coincident markers in screen space without changing coordinates."""
        rect = self.plot_rect()
        groups = []
        for lon, lat, label, color in self.visible_points():
            for group in groups:
                if (abs(self._x(lon, rect) - self._x(group[0], rect)) < 14
                        and abs(self._y(lat, rect) - self._y(group[1], rect)) < 14):
                    if label not in group[2]:
                        group[2].append(label)
                    break
            else:
                groups.append([lon, lat, [label], color])
        return [(lon, lat, ' / '.join(labels), color) for lon, lat, labels, color in groups]

    # --- 绘制 -------------------------------------------------------------
    def paintEvent(self, _event) -> None:  # noqa: D401
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing, True)
        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        self._bg = QColor('#24272e' if dark else '#FBFCFD')
        self._grid_pen = QPen(QColor('#39424f' if dark else '#D0D7DE'), 1)
        self._axis_pen = QPen(QColor('#77869a' if dark else '#8C959F'), 1)
        foreground = QColor('#eff2f8' if dark else '#1F2328')
        qp.fillRect(self.rect(), self._bg)
        rect = self.plot_rect()
        # 画经纬网。
        qp.setFont(self._label_font)
        # 纬线（横），从北到南。
        lat = _LAT_MAX
        while lat >= _LAT_MIN - 1e-9:
            y = int(self._y(lat, rect))
            qp.setPen(self._axis_pen if abs(lat) < 1e-9 else self._grid_pen)
            qp.drawLine(rect.left(), y, rect.right(), y)
            qp.setPen(QColor('#aeb9c9' if dark else '#57606A'))
            qp.drawText(QPoint(rect.left() - _PAD + 4, y + 3), f"{lat:g}°")
            lat -= _GRID_STEP
        # 经线（竖）。
        lon = _LON_MIN
        while lon <= _LON_MAX + 1e-9:
            x = int(self._x(lon, rect))
            qp.setPen(self._axis_pen if abs(lon) < 1e-9 else self._grid_pen)
            qp.drawLine(x, rect.top(), x, rect.bottom())
            qp.setPen(QColor('#aeb9c9' if dark else '#57606A'))
            qp.drawText(QPoint(x - 6, rect.bottom() + 14), f"{lon:g}°")
            lon += _GRID_STEP
        # 画点。
        for lon_deg, lat_deg, label, color_name in self.display_points():
            x = int(round(self._x(lon_deg, rect)))
            y = int(round(self._y(lat_deg, rect)))
            if dark:
                color_name = {'#0969DA': '#60a7ff', '#CF222E': '#ff8790'}.get(color_name, color_name)
            qp.setBrush(QColor(color_name))
            qp.setPen(QPen(foreground, 1))
            qp.drawEllipse(QPoint(x, y), 5, 5)
            qp.setPen(foreground)
            label_x = min(x + 8, self.width() - qp.fontMetrics().horizontalAdvance(label) - 4)
            qp.drawText(QPoint(max(4, label_x), max(qp.fontMetrics().height(), y - 6)), label)

    def mousePressEvent(self, event) -> None:
        rect = self.plot_rect()
        if not rect.contains(event.pos()):
            return
        lon = self._inv_x(event.pos().x(), rect)
        lat = self._inv_y(event.pos().y(), rect)
        self.point_clicked.emit(lon, lat)

    def mouseMoveEvent(self, event) -> None:
        """hover：把光标所在像素反算为 (lon, lat) 并发出，供面板状态行实时显示。"""
        rect = self.plot_rect()
        pos = event.position().toPoint() if hasattr(event, "position") else event.pos()
        if not rect.contains(pos):
            self.hover_left.emit()
            return
        lon = self._inv_x(pos.x(), rect)
        lat = self._inv_y(pos.y(), rect)
        self.hover_moved.emit(lon, lat)

    def leaveEvent(self, _event) -> None:  # noqa: D401
        self.hover_left.emit()

    # --- 坐标换算 ---------------------------------------------------------
    def plot_rect(self) -> QRect:
        r = self.rect().adjusted(_PAD, _PAD, -_PAD, -_PAD)
        return r

    def _x(self, lon_deg: float, rect: QRect) -> float:
        t = (lon_deg - _LON_MIN) / (_LON_MAX - _LON_MIN)
        return rect.left() + t * rect.width()

    def _y(self, lat_deg: float, rect: QRect) -> float:
        # 注意：屏幕 y 向下增大，而 lat 向上增大。
        t = (_LAT_MAX - lat_deg) / (_LAT_MAX - _LAT_MIN)
        return rect.top() + t * rect.height()

    def _inv_x(self, px: int, rect: QRect) -> float:
        return _LON_MIN + (px - rect.left()) / rect.width() * (_LON_MAX - _LON_MIN)

    def _inv_y(self, py: int, rect: QRect) -> float:
        return _LAT_MAX - (py - rect.top()) / rect.height() * (_LAT_MAX - _LAT_MIN)


class MapPreviewDock(QDockWidget):
    """Offline map for converted coordinates and temporary user points."""

    def __init__(self, signal_handler, parent=None):
        super().__init__("嵌入地图", parent)
        self._sh = signal_handler
        self.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)
        # 嵌入面板比弹窗更紧凑；仍给一个可用的可读尺寸。
        self._container = QWidget(self)
        lay = QVBoxLayout(self._container)
        lay.setContentsMargins(2, 2, 2, 2)
        self.canvas = _MapCanvas(min_size=(300, 200))
        row = QHBoxLayout()
        lay.addLayout(row, 1)
        row.addWidget(self.canvas, 1)
        self.manual_points = []
        self.editor = QScrollArea()
        self.editor.setMaximumWidth(220)
        self.editor.setWidgetResizable(True)
        panel = QWidget()
        fields = QVBoxLayout(panel)
        self.lon_edit = QLineEdit()
        self.lat_edit = QLineEdit()
        self.plot_button = QPushButton()
        self.load_button = QPushButton()
        self.clear_button = QPushButton()
        self.point_list = QLabel()
        self.point_list.setWordWrap(True)
        for widget in (self.lon_edit, self.lat_edit, self.plot_button, self.load_button,
                       self.clear_button, self.point_list):
            fields.addWidget(widget)
        fields.addStretch()
        self.editor.setWidget(panel)
        row.addWidget(self.editor)
        self.editor.hide()
        self.editor_toggle = QPushButton()
        self.editor_toggle.setCheckable(True)
        self.editor_toggle.toggled.connect(self.editor.setVisible)
        self.plot_button.clicked.connect(self._on_plot_manual)
        self.canvas.point_clicked.connect(self._on_canvas_click)
        self.clear_button.clicked.connect(self._on_clear)
        self.load_button.clicked.connect(self._load_last_geodetic)
        toolbar = QHBoxLayout()
        lay.addLayout(toolbar)
        toolbar.addWidget(self.editor_toggle)
        self.status = QLabel("尚未转换。先在主面板做一次含大地坐标的转换。")
        self.status.setStyleSheet("color: #57606A;")
        self.status.setWordWrap(True)
        toolbar.addWidget(self.status, 1)
        # 鼠标 hover 实时坐标行（Phase 4 升级）。
        self.cursor_label = QLabel(self._tr("移动鼠标到画布查看坐标…", "Move over the map to inspect coordinates…"))
        self.cursor_label.setStyleSheet("color: #0969DA;")
        lay.addWidget(self.cursor_label)
        self.setWidget(self._container)
        self.canvas.hover_moved.connect(self._on_hover_moved)
        self.canvas.hover_left.connect(self._on_hover_left)

    def _tr(self, zh, en):
        return zh if getattr(self._sh, "_current_lang", "zh") == "zh" else en

    def refresh(self) -> None:
        """读 SignalHandler 上 last_input/output_geodetic 并打到画布上。

        被 `SignalHandler.perform_conversion` 成功末尾调用，使嵌入面板随每次转换
        自动刷新。也由菜单切换显隐后首显时调用一次。
        """
        zh = getattr(self._sh, "_current_lang", "zh") == "zh"
        self.setWindowTitle("离线地图" if zh else "Offline map")
        self.cursor_label.setText(self._tr("移动鼠标到画布查看坐标…", "Move over the map to inspect coordinates…"))
        self.editor_toggle.setText(self._tr("手动打点", "Manual points"))
        self.lon_edit.setPlaceholderText(self._tr("经度，例如 116.4", "Longitude, e.g. 116.4"))
        self.lat_edit.setPlaceholderText(self._tr("纬度，例如 39.9", "Latitude, e.g. 39.9"))
        self.plot_button.setText(self._tr("打点", "Plot point"))
        self.load_button.setText(self._tr("载入最近转换的经纬点", "Load last converted points"))
        self.clear_button.setText(self._tr("清空", "Clear"))
        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        self.status.setStyleSheet('color: ' + ('#aeb9c9' if dark else '#57606A'))
        self.cursor_label.setStyleSheet('color: ' + ('#60a7ff' if dark else '#0969DA'))
        pts: list[tuple[float, float, str, str]] = []
        inp = getattr(self._sh, "last_input_geodetic", None)
        out = getattr(self._sh, "last_output_geodetic", None)
        if inp is not None:
            lon, lat = inp
            pts.append((lon, lat, self._tr("输入点", "Input point"), "#0969DA"))  # blue
        if out is not None:
            lon, lat = out
            pts.append((lon, lat, self._tr("输出点", "Output point"), "#CF222E"))  # red
        for lon, lat, clicked in self.manual_points:
            label = self._tr("点击点", "Clicked point") if clicked else self._tr("手动点", "Manual point")
            pts.append((lon, lat, label, "#1A7F37" if clicked else "#0969DA"))
        self._sync_point_list(pts)
        if not pts:
            self.status.setText("暂无可定位的转换结果。" if zh else "No result available to locate.")
            self.canvas.clear_points()
            return
        self.canvas.set_points(pts)
        out_of_range = [p for p in pts if not (_LON_MIN <= p[0] <= _LON_MAX and _LAT_MIN <= p[1] <= _LAT_MAX)]
        self.status.setText(("部分点超出显示范围。" if zh else "Some points lie outside the display extent.") if out_of_range else
                            ("蓝：输入 · 红：输出；重合点合并显示。" if zh else "Blue: input · Red: output; coincident points are combined."))

    def _on_plot_manual(self) -> None:
        try:
            lon = float(self.lon_edit.text())
            lat = float(self.lat_edit.text())
        except ValueError:
            self.status.setText(self._tr("经度/纬度需为十进制数字。", "Longitude and latitude must be decimal numbers."))
            return
        self.manual_points.append((lon, lat, False))
        self.refresh()

    def _on_canvas_click(self, lon: float, lat: float) -> None:
        self.lon_edit.setText(f"{lon:.4f}")
        self.lat_edit.setText(f"{lat:.4f}")
        self.manual_points.append((lon, lat, True))
        self.refresh()

    def _on_clear(self):
        self.manual_points.clear()
        self.canvas.clear_points()
        self._sync_point_list([])
        self.status.setText(self._tr("已清空。", "Cleared."))

    def _load_last_geodetic(self):
        self.manual_points.clear()
        self.refresh()

    def _sync_point_list(self, pts) -> None:
        if not pts:
            self.point_list.setText(self._tr("（无）", "(none)"))
            return
        lines = []
        for lon, lat, label, color in pts:
            lines.append(f'<span style="color:{color}">●</span> {label}: ({lon:.4f}, {lat:.4f})')
        self.point_list.setText("<br>".join(lines))

    def _on_hover_moved(self, lon: float, lat: float) -> None:
        self.cursor_label.setText(f"{self._tr('光标', 'Cursor')}: lon {lon:.4f}°, lat {lat:.4f}°")

    def _on_hover_left(self) -> None:
        self.cursor_label.setText(self._tr("光标已离开画布", "Cursor left the map"))
