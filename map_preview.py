# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase 4 (v0.3.0): 离线地图预览。

`MapPreviewDialog` 是一个完全代码构建的 QDialog，不依赖网络或 QtWebEngine。
左侧 `_MapCanvas` 用 QPainter 绘世界经纬网，把最近转换的一条经纬记录打点
在真实地理位置上；右侧编辑框可手输 lon/lat 也可直接点画布取点。

设计约束：
- ui.py 是 Qt Designer 生成源，绝不能直接编辑——本模块和 BatchDialog /
  DatumTransformDialog 一样走 SignalHandler.__init__ 程序期addAction 路径挂到
  「文件」菜单，全程不动 ui.py。
- 画布只画 lon/lat 平面坐标。平面 / ECEF 输出的数值本身没有地理经纬含义，
  所以「打点」只取最近转换中真正写过 lon/lat 的那一侧（SignalHandler 在
  perform_conversion 成功路径里捕获 last_input_geodetic / last_output_geodetic）。
- 经纬范围固定 [-180,180]×[-90,90]；超出范围的点会被裁剪并在状态栏标注。
"""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDockWidget,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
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


class MapPreviewDialog(QDialog):
    """离线地图预览对话框。从 SignalHandler.show_map_preview() 打开。"""

    def __init__(self, signal_handler, parent=None):
        super().__init__(parent)
        self._sh = signal_handler
        self.setWindowTitle(self._tr("地图预览（离线经纬网）", "Offline map preview"))
        self._build_ui()
        self._load_last_geodetic()

    def _tr(self, zh, en):
        return zh if getattr(self._sh, "_current_lang", "zh") == "zh" else en

    # --- UI ----------------------------------------------------------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        row = QHBoxLayout()
        root.addLayout(row, 1)

        self.canvas = _MapCanvas()
        row.addWidget(self.canvas, 1)

        side = QVBoxLayout()
        row.addLayout(side, 0)

        side.addWidget(QLabel(self._tr("手动打点（经度 / 纬度）", "Plot longitude / latitude")))
        self.lon_edit = QLineEdit()
        self.lon_edit.setPlaceholderText(self._tr("经度，例如 116.4", "Longitude, e.g. 116.4"))
        self.lat_edit = QLineEdit()
        self.lat_edit.setPlaceholderText(self._tr("纬度，例如 39.9", "Latitude, e.g. 39.9"))
        side.addWidget(self.lon_edit)
        side.addWidget(self.lat_edit)
        plot_btn = QPushButton(self._tr("打点", "Plot point"))
        plot_btn.clicked.connect(self._on_plot_manual)
        side.addWidget(plot_btn)

        load_btn = QPushButton(self._tr("载入最近转换的经纬点", "Load last converted point"))
        load_btn.clicked.connect(self._load_last_geodetic)
        side.addWidget(load_btn)
        clear_btn = QPushButton(self._tr("清空", "Clear"))
        clear_btn.clicked.connect(self._on_clear)
        side.addWidget(clear_btn)

        side.addWidget(QLabel(self._tr("点位列表", "Points")))
        self.point_list = QLabel(self._tr("（无）", "(none)"))
        self.point_list.setWordWrap(True)
        side.addWidget(self.point_list, 1)
        # 鼠标 hover 实时坐标行（Phase 4 升级）。
        self.cursor_label = QLabel(self._tr("移动鼠标到画布查看坐标…", "Move over map to inspect coordinates…"))
        self.cursor_label.setStyleSheet("color: #0969DA;")
        side.addWidget(self.cursor_label)

        self.status = QLabel("")
        self.status.setStyleSheet("color: #57606A;")
        side.addWidget(self.status)

        self.canvas.point_clicked.connect(self._on_canvas_click)
        self.canvas.hover_moved.connect(self._on_hover_moved)
        self.canvas.hover_left.connect(self._on_hover_left)

    # --- 槽 ----------------------------------------------------------------
    def _on_plot_manual(self) -> None:
        try:
            lon = float(self.lon_edit.text())
            lat = float(self.lat_edit.text())
        except ValueError:
            self.status.setText(self._tr("经度/纬度需为十进制数字。", "Longitude and latitude must be decimal numbers."))
            return
        self._append_point(lon, lat, self._tr("手动点", "Manual point"), "#0969DA")

    def _on_canvas_click(self, lon: float, lat: float) -> None:
        self.lon_edit.setText(f"{lon:.4f}")
        self.lat_edit.setText(f"{lat:.4f}")
        self._append_point(lon, lat, self._tr("点击点", "Clicked point"), "#1A7F37")

    def _on_hover_moved(self, lon: float, lat: float) -> None:
        self.cursor_label.setText(f"{self._tr('光标', 'Cursor')}: lon {lon:.4f}°, lat {lat:.4f}°")

    def _on_hover_left(self) -> None:
        self.cursor_label.setText(self._tr("光标已离开画布", "Cursor left the map"))

    def _on_clear(self) -> None:
        self.canvas.clear_points()
        self.point_list.setText(self._tr("（无）", "(none)"))
        self.status.setText(self._tr("已清空。", "Cleared."))

    def _load_last_geodetic(self) -> None:
        pts: list[tuple[float, float, str, str]] = []
        inp = getattr(self._sh, "last_input_geodetic", None)
        out = getattr(self._sh, "last_output_geodetic", None)
        if inp is not None:
            lon, lat = inp
            pts.append((lon, lat, self._tr("输入点", "Input point"), "#0969DA"))  # blue
        if out is not None:
            lon, lat = out
            pts.append((lon, lat, self._tr("输出点", "Output point"), "#CF222E"))  # red
        if not pts:
            self.status.setText(self._tr("尚无经纬记录：请先转换一个可定位的坐标。", "No location yet. Convert a coordinate first."))
            self.canvas.clear_points()
            self.point_list.setText(self._tr("（无）", "(none)"))
            return
        self.canvas.set_points(pts)
        self._sync_point_list(pts)
        out_of_range = [p for p in pts if not (_LON_MIN <= p[0] <= _LON_MAX and _LAT_MIN <= p[1] <= _LAT_MAX)]
        if out_of_range:
            self.status.setText(self._tr("部分点超出世界范围已裁剪。", "Some points are outside the map extent."))
        else:
            self.status.setText("")

    def _append_point(self, lon: float, lat: float, label: str, color: str) -> None:
        # 读取当前画布点：这里 _points 是私有的，但不暴露 getter 也没必要——
        # 直接重建列表：手动/点击点不保存到 SignalHandler，仅画布上的临时点。
        # 但 set_points 替换了 _points，所以从 canvas 取当前再追加。
        cur = list(self.canvas._points)  # noqa: SLF001
        cur.append((lon, lat, label, color))
        self.canvas.set_points(cur)
        self._sync_point_list(cur)
        if not (_LON_MIN <= lon <= _LON_MAX and _LAT_MIN <= lat <= _LAT_MAX):
            self.status.setText(self._tr("该点超出世界范围已裁剪。", "Point is outside the map extent."))
        else:
            self.status.setText("")

    def _sync_point_list(self, pts) -> None:
        if not pts:
            self.point_list.setText(self._tr("（无）", "(none)"))
            return
        lines = []
        for lon, lat, label, color in pts:
            lines.append(f'<span style="color:{color}">●</span> {label}: ({lon:.4f}, {lat:.4f})')
        self.point_list.setText("<br>".join(lines))


class MapPreviewDock(QDockWidget):
    """嵌入主窗右侧的常驻离线地图预览面板（Phase 4 升级）。

    与 `MapPreviewDialog` 共用 `_MapCanvas`，但不带手动打点控件——它只做一件事：
    每次 `SignalHandler.perform_conversion` 成功后调 `refresh()`，把最近一次转换里真正
    写过 lon/lat 的那一側（input/output geodetic）画到嵌在主窗右侧的画布上。
    零网络 / 零新依赖 / offscreen-CI 友好。由 `SignalHandler._attach_map_dock` 经
    `QMainWindow.addDockWidget(Qt.RightDockWidgetArea, ...)` 程序期挂入——不动 ui.py
    （Qt Designer 生成源），与 BatchDialog / DatumTransformDialog 路径一致。
    """

    def __init__(self, signal_handler, parent=None):
        super().__init__("嵌入地图", parent)
        self._sh = signal_handler
        self.setAllowedAreas(Qt.DockWidgetArea.BottomDockWidgetArea)
        # 嵌入面板比弹窗更紧凑；仍给一个可用的可读尺寸。
        self._container = QWidget(self)
        lay = QVBoxLayout(self._container)
        lay.setContentsMargins(2, 2, 2, 2)
        self.canvas = _MapCanvas(min_size=(300, 200))
        lay.addWidget(self.canvas, 1)
        self.status = QLabel("尚未转换。先在主面板做一次含大地坐标的转换。")
        self.status.setStyleSheet("color: #57606A;")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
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
        if not pts:
            self.status.setText("暂无可定位的转换结果。" if zh else "No result available to locate.")
            self.canvas.clear_points()
            return
        self.canvas.set_points(pts)
        out_of_range = [p for p in pts if not (_LON_MIN <= p[0] <= _LON_MAX and _LAT_MIN <= p[1] <= _LAT_MAX)]
        self.status.setText(("部分点超出显示范围。" if zh else "Some points lie outside the display extent.") if out_of_range else
                            ("蓝：输入 · 红：输出；重合点合并显示。" if zh else "Blue: input · Red: output; coincident points are combined."))

    def _on_hover_moved(self, lon: float, lat: float) -> None:
        self.cursor_label.setText(f"{self._tr('光标', 'Cursor')}: lon {lon:.4f}°, lat {lat:.4f}°")

    def _on_hover_left(self) -> None:
        self.cursor_label.setText(self._tr("光标已离开画布", "Cursor left the map"))
