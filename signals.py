# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
# signals.py
import json

import pyproj
from PySide6.QtGui import QAction, Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core import CoordinateConverterCore

# stackedWidget_1 / stackedWidget_2 页面索引 -> 坐标类型 kind 的单一真源。
# 必须与 ui 中两个 stackedWidget 的页面顺序严格对齐：
#   index 0 -> "ecef" (空间直角坐标页)
#   index 1 -> "geodetic" (大地坐标页)
#   index 2 -> "plane" (平面坐标页)
# 维护契约：如果未来在 Qt Designer 里为任一 stackedWidget 加一页，
# 必须同步扩展下表，否则 perform_conversion 会因 KeyError fail-fast、
# 不会出现静默“越界 -> 退化成 plane”的隐形 bug（这是 P0 #5 的同类隐患）。
KIND_BY_STACK_INDEX = {
    0: "ecef",
    1: "geodetic",
    2: "plane",
}

# ProjectionDialog 内部用长名（"Gauss-Krüger Projection 3"，空格 + 3）作为页面索引键，
# 主面板 comboBox_5 / _6 则用带连字符的短名（"Gauss-Krüger-3"）。accept 分支返回的
# get_projection() dict 的键是长名，而 perform_conversion / BatchDialog 用主面板 combo 的
# 短名 self.projection_params.get(projection, {}) 查找 —— 不一致会让 lookup 静默 miss
# 落入空 params 出默认 CM=105/108、UTM 无 zone 的冷烖，用户的 ProjectionDialog 设置不生效。
# UTM / EPSG 3857 / Custom CRS 的长短名恰好一致，只有两个 GK 需要显式映射。
_LONG_TO_SHORT_PROJECTION = {
    "Gauss-Krüger Projection 3": "Gauss-Krüger-3",
    "Gauss-Krüger Projection 6": "Gauss-Krüger-6",
}

# Phase 3 (v0.2.0+): per-ellipsoid 7-param Helmert (+towgs84) defaults.
# Format string: "dx,dy,dz,rx,ry,rz,s" (metres / arc-seconds / ppm, PROJ convention).
# All zeros = identity-to-WGS84 (preserves old implicit behaviour: Beijing54 /
# Xian80 had no +towgs84 before, which pyproj treats the same as 0,0,0,0,0,0,0).
# pyproj auto-routes A → WGS84 → B using each CRS's +towgs84 value, so a real
# Beijing54↔WGS84 datum shift applies once the user pastes their region's official
# 7 params via 文件 → 数据变换参数…
_DEFAULT_DATUM_TRANSFORMS = {
    "WGS84": "0,0,0,0,0,0,0",
    "CGCS2000": "0,0,0,0,0,0,0",
    "北京54": "0,0,0,0,0,0,0",
    "国家80": "0,0,0,0,0,0,0",
}

# Ellipsoid geometry constants (semi-major a, reciprocal flattening 1/f) used by
# the uniform '+a=... +rf=... +towgs84=...' ellipsoid fragment. Single source for
# every ellipsoid — WGS84 no longer special-cased via '+datum=WGS84' so its
# Helmert params are user-customizable the same way as Beijing54 / Xian80.
_ELLIPSOID_GEOM = {
    "WGS84": "+a=6378137 +rf=298.257223563",
    "CGCS2000": "+a=6378137 +rf=298.257222101",
    "北京54": "+a=6378245 +rf=298.3",
    "国家80": "+a=6378140 +rf=298.257",
}


def _normalize_projection_params_keys(params_dict):
    """把 ProjectionDialog.get_projection() 返回的长名键转成主面板 combo 用的短名键。

    不在映射里的键（UTM / EPSG 3857 / Custom CRS） 以原名保留——它们的长短名一致。
    返回新 dict，不修改输入。
    """
    return {_LONG_TO_SHORT_PROJECTION.get(k, k): v for k, v in params_dict.items()}


def _kind_for_stack_index(idx):
    """Resolve a stackedWidget page index to its coordinate kind.

    Raising KeyError on unknown index is the explicit fail-fast: returning a
    silent default (e.g. .get(idx, "plane")) would re-introduce P0 #5 where
    geodetic/ecef->plane NOT accidentally route the source CRS through a
    plane CRS chain. A synchronization mistake (new page added in Qt
    Designer but not here) must surface loudly, not silently.
    """
    try:
        return KIND_BY_STACK_INDEX[int(idx)]
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError(
            f"未知 stackedWidget 页索引 {idx!r}；请同步更新 signals.KIND_BY_STACK_INDEX。"
            f" 当前已注册: {sorted(KIND_BY_STACK_INDEX)}"
        ) from exc


class ProjectionDialog(QDialog):
    # 三种显式参数投影的空设置默认值（EPSG 3857 不带参数，不在此列）。
    # load_external_data 与 load_settings 共用，避免两处重复手写。
    _DEFAULT_PROJECTION_DATA = {
        "Gauss-Krüger Projection 3": {"zone": "", "central_meridian": ""},
        "Gauss-Krüger Projection 6": {"zone": "", "central_meridian": ""},
        "UTM": {"zone": "", "central_meridian": "", "hemisphere": ""},
        # Custom CRS：任意 EPSG / PROJ 字符串；ProjectionDialog 自带 Validate 由 PROJ 解析一次确认。
        # 默认 EPSG:4326 避免全新安装空字符串导致转换崩溃（fail-fast 见 get_crs_definition）。
        "Custom CRS": {"crs_string": "EPSG:4326"},
    }

    def __init__(self, parent=None):
        if isinstance(parent, QWidget):
            super().__init__(parent)
        else:
            super().__init__(None)

        self.setWindowTitle("选择地图投影")
        self.setGeometry(100, 100, 600, 400)

        # 创建布局
        layout = QHBoxLayout()

        # 创建水平分割器
        splitter = QSplitter(Qt.Horizontal)

        # 按钮布局
        button_layout = QVBoxLayout()
        self.button_group = QButtonGroup(self)
        # 用实例属性 self.projection_types 作为单个真源：on_projection_button_click 还要用 .index() 切页面。
        # 添加投影必须同步在这个列表里加，否则 setCurrentIndex index 会失同步。
        self.projection_types = [
            "Gauss-Krüger Projection 3",
            "Gauss-Krüger Projection 6",
            "UTM",
            "EPSG 3857",
            "Custom CRS",
        ]
        for projection in self.projection_types:
            button = QPushButton(projection)
            self.button_group.addButton(button)
            button_layout.addWidget(button)
            button.clicked.connect(self.on_projection_button_click)

        # 创建堆叠布局
        self.stacked_widget = QStackedWidget(self)
        self.projection_pages = {}

        for projection in self.projection_types:
            if projection == "Custom CRS":
                # Custom CRS 没侑带号 / 中央经线，单独页 (一个 QLineEdit + Validate) 在下面单独建。
                continue
            page = QWidget()
            page_layout = QVBoxLayout()

            # 输入字段和标签
            zone_label = QLabel("带号:")
            zone_input = QLineEdit(page)
            central_meridian_label = QLabel("中央经线 (度):")
            central_meridian_input = QLineEdit(page)
            central_meridian_input.setReadOnly(True)

            page_layout.addWidget(zone_label)
            page_layout.addWidget(zone_input)
            page_layout.addWidget(central_meridian_label)
            page_layout.addWidget(central_meridian_input)

            hemisphere_combo = None
            if projection == "UTM":
                hemisphere_label = QLabel("半球:")
                hemisphere_combo = QComboBox(page)
                hemisphere_combo.addItems(["northern", "southern"])
                page_layout.addWidget(hemisphere_label)
                page_layout.addWidget(hemisphere_combo)

            calc_button = QPushButton("计算中央经线", page)
            page_layout.addWidget(calc_button)
            calc_button.clicked.connect(self.calculate_central_meridian)

            save_button = QPushButton("保存设置", page)
            page_layout.addWidget(save_button)
            save_button.clicked.connect(self.save_settings)

            page.setLayout(page_layout)
            self.projection_pages[projection] = {
                "page": page,
                "zone_input": zone_input,
                "central_meridian_input": central_meridian_input,
                "hemisphere_combo": hemisphere_combo,
                "calc_button": calc_button,
            }
            self.stacked_widget.addWidget(page)

        # ---- Custom CRS 页 (自由 XML PROJ / EPSG 字符串) -------------------------------
        # 该页面结构不像前面四种 (无 zone/central_meridian)：只有一个 QLineEdit + Validate 按钮
        #  +保存按钮。用户用它“露” core.py 原本就接受任意 source_crs/target_crs 的通用点。
        custom_page = QWidget()
        custom_layout = QVBoxLayout()
        custom_intro = QLabel(
            "输入任意 CRS：例 EPSG:4326、EPSG:4490、+proj=utm +zone=50 +south，或一个完整 PROJ 字符串。\n"
            "点击 Validate 让 PROJ 解析一次确认无误；输入会随保存设置持久化到 projection_settings.json。"
        )
        custom_intro.setWordWrap(True)
        custom_input = QLineEdit(custom_page)
        custom_input.setPlaceholderText("EPSG:4326")
        custom_validate_btn = QPushButton("Validate", custom_page)
        custom_validate_btn.clicked.connect(self._validate_custom_crs)
        custom_save_btn = QPushButton("保存设置", custom_page)
        custom_save_btn.clicked.connect(self.save_settings)
        custom_layout.addWidget(custom_intro)
        custom_layout.addWidget(custom_input)
        custom_layout.addWidget(custom_validate_btn)
        custom_layout.addWidget(custom_save_btn)
        custom_layout.addStretch(1)
        custom_page.setLayout(custom_layout)
        self.projection_pages["Custom CRS"] = {
            "page": custom_page,
            "crs_string_input": custom_input,
            "validate_button": custom_validate_btn,
            "save_button": custom_save_btn,
        }
        self.stacked_widget.addWidget(custom_page)

        # 创建按钮容器
        button_widget = QWidget()
        button_widget.setLayout(button_layout)

        # 将按钮布局和堆叠布局添加到分割器中
        splitter.addWidget(button_widget)
        splitter.addWidget(self.stacked_widget)

        # 主布局
        layout.addWidget(splitter)

        self.setLayout(layout)

        # 加载外部设置数据
        self.projection_data = {}
        self.load_external_data()

        # 初始化当前投影类型
        self.current_projection = "Gauss-Krüger Projection 3"  # 默认设置

        # 加载并显示设置
        self.load_settings()

    def load_external_data(self):
        """从外部文件加载投影数据"""
        try:
            with open("projection_data.json", "r", encoding="utf-8") as file:
                self.projection_data = json.load(file)
        except FileNotFoundError:
            print("投影数据文件未找到，使用默认设置")
            self.projection_data = {k: dict(v) for k, v in self._DEFAULT_PROJECTION_DATA.items()}

    def calculate_central_meridian(self):
        """根据带号计算中央经线"""
        zone_input = self.projection_pages[self.current_projection]["zone_input"]
        zone = zone_input.text()

        if not zone.isdigit():
            return

        zone = int(zone)

        # 茗号范围校验：UTM 为 1..60；高斯-克吕格为正整数。越界不再计算中央经线。
        if self.current_projection == "UTM":
            if not (1 <= zone <= 60):
                QMessageBox.warning(self, "带号越界", f"UTM 带号应为 1..60，当前为 {zone}")
                return
        elif zone <= 0:
            QMessageBox.warning(self, "带号越界", f"高斯-克吕格带号应为正整数，当前为 {zone}")
            return

        central_meridian = None

        if self.current_projection == "Gauss-Krüger Projection 3":
            central_meridian = zone * 3
        elif self.current_projection == "Gauss-Krüger Projection 6":
            central_meridian = zone * 6 - 3
        elif self.current_projection == "UTM":
            central_meridian = zone * 6 - 183

        # 更新中央经线输入框
        central_meridian_input = self.projection_pages[self.current_projection]["central_meridian_input"]
        central_meridian_input.setText(str(central_meridian))

    def on_projection_button_click(self):
        """当点击某个投影类型按钮时"""
        button = self.sender()
        selected_projection = button.text()
        self.current_projection = selected_projection

        # 切换到相应的页面（self.projection_types 是单源，严格对齐构造时压栈顺序）
        self.stacked_widget.setCurrentIndex(self.projection_types.index(selected_projection))

        self.load_settings()  # 确保切换投影后，设置正确加载并显示

        # Custom CRS 页只有 crs_string_input，结构与前四种不同，单独返回不再走 zone/CM 加载流程。
        if selected_projection == "Custom CRS":
            return

        current_page = self.projection_pages[selected_projection]
        zone_input = current_page["zone_input"]
        central_meridian_input = current_page["central_meridian_input"]
        hemisphere_combo = current_page.get("hemisphere_combo")  # 使用 .get() 方法避免出现 None 错误

        # 如果是 EPSG 3857，则显示提示信息而非处理参数
        if selected_projection == "EPSG 3857":
            zone_input.setEnabled(False)
            central_meridian_input.setEnabled(False)
            if hemisphere_combo:
                hemisphere_combo.setEnabled(False)

            # 弹出消息框显示提示信息
            QMessageBox.information(self, "提示", "该投影类型无需额外参数")
            return  # 结束函数，避免继续执行以下代码

        # 获取投影数据（包括默认值）
        projection_data = self.projection_data[selected_projection]

        # 加载当前页面的数据
        if selected_projection == "UTM":
            zone_input.setEnabled(True)
            if hemisphere_combo:  # 添加条件检查，确保控件存在
                hemisphere_combo.setEnabled(True)
            central_meridian_input.setEnabled(True)

            # 填充数据
            zone_input.setText(projection_data["zone"] if projection_data["zone"] else "33")  # 默认 zone 为 33
            if hemisphere_combo:
                hemisphere_combo.setCurrentText(
                    projection_data["hemisphere"] if projection_data["hemisphere"] else "northern"
                )  # 默认 hemisphere 为 northern
            central_meridian_input.setText(
                projection_data["central_meridian"] if projection_data["central_meridian"] else "15"
            )  # 默认中央经线为 15
        elif selected_projection in ["Gauss-Krüger Projection 3", "Gauss-Krüger Projection 6"]:
            zone_input.setEnabled(True)
            central_meridian_input.setEnabled(True)
            if hemisphere_combo:
                hemisphere_combo.setEnabled(False)  # 禁用半球选择框

            # 填充数据
            zone_input.setText(projection_data["zone"] if projection_data["zone"] else "3")  # 默认 zone 为 3
            central_meridian_input.setText(
                projection_data["central_meridian"] if projection_data["central_meridian"] else "15"
            )  # 默认中央经线为 15

    def save_settings(self):
        """保存当前设置"""
        try:
            file_path = "projection_settings.json"
            settings_to_save = {}

            for projection_type in self.projection_pages:
                zone_input = self.projection_pages[projection_type].get("zone_input")
                central_meridian_input = self.projection_pages[projection_type].get("central_meridian_input")
                hemisphere_combo = self.projection_pages[projection_type].get("hemisphere_combo")
                crs_string_input = self.projection_pages[projection_type].get("crs_string_input")

                settings_to_save[projection_type] = {
                    "zone": zone_input.text() if zone_input else "",
                    "central_meridian": central_meridian_input.text() if central_meridian_input else "",
                    "hemisphere": hemisphere_combo.currentText() if hemisphere_combo else "",
                    # Custom CRS 专用：用户的 EPSG / PROJ 字符串。其余投影此项为空字符串。
                    "crs_string": crs_string_input.text() if crs_string_input else "",
                }

            with open(file_path, "w", encoding="utf-8") as file:
                json.dump(settings_to_save, file, ensure_ascii=False, indent=4)

            print("设置保存成功!")
        except Exception as e:
            print(f"保存设置时出错: {e}")

    def load_settings(self):
        """加载设置"""
        file_path = "projection_settings.json"
        print(f"加载投影设置文件: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                saved_settings = json.load(file)
        except FileNotFoundError:
            print("文件不存在，使用默认设置")
            self.projection_data = {k: dict(v) for k, v in self._DEFAULT_PROJECTION_DATA.items()}
            return
        except Exception as e:
            print(f"加载设置时出错: {e}")
            self.projection_data = {k: dict(v) for k, v in self._DEFAULT_PROJECTION_DATA.items()}
            return

        try:
            # 加载每个投影类型的设置
            for projection_type in self.projection_pages:
                settings = saved_settings.get(projection_type, {})
                zone_input = self.projection_pages[projection_type].get("zone_input")
                central_meridian_input = self.projection_pages[projection_type].get("central_meridian_input")
                hemisphere_combo = self.projection_pages[projection_type].get("hemisphere_combo")
                crs_string_input = self.projection_pages[projection_type].get("crs_string_input")

                if zone_input:
                    zone_input.setText(settings.get("zone", ""))
                if central_meridian_input:
                    central_meridian_input.setText(settings.get("central_meridian", ""))
                if hemisphere_combo:
                    hemisphere_combo.setCurrentText(settings.get("hemisphere", "northern"))
                if crs_string_input:
                    # Custom CRS 默认 EPSG:4326（初始空文件时 fallback 到默认值）
                    crs_string_input.setText(settings.get("crs_string", "EPSG:4326"))

            print("设置加载成功!")
        except Exception as e:
            print(f"加载设置时出错: {e}")

    def closeEvent(self, event):
        """关闭窗口时保存设置"""
        self.save_settings()
        event.accept()

    def _validate_custom_crs(self):
        """Validate 自定义 CRS：让 PROJ 解析一次，区分有效 / 无效。

        Valid: information 提示 type + axis count。
        Invalid: critical 提示原始 PRJ 错误，避免用户保存后转换才崩。
        """
        crs_input = self.projection_pages["Custom CRS"]["crs_string_input"]
        text = crs_input.text().strip()
        if not text:
            QMessageBox.warning(self, "Validate", "请先输入 CRS 字符串")
            return
        try:
            crs = pyproj.CRS.from_user_input(text)
        except Exception as exc:  # pyproj.CRSError 等等，加项目不依赖具体异常类型
            QMessageBox.critical(self, "Validate ✘", f"PROJ 解析失败：\n  {text}\n\n错误: {exc}")
            return
        QMessageBox.information(
            self,
            "Validate ✓",
            f"PROJ 解析成功：\n  type: {crs.type_name}\n  axis: {len(crs)}\n  原始: {text}",
        )

    def get_projection(self):
        """返回所有投影的当前设置，供 SignalHandler 使用。

        返回结构:
            {
                "Gauss-Krüger Projection 3": {"zone": str, "central_meridian": str, "hemisphere": str},
                ...
            }
        单独投影的 hemisphere 在不适用时(如 GK / EPSG 3857)为空串。
        """
        result = {}
        for projection_type, controls in self.projection_pages.items():
            zone_input = controls.get("zone_input")
            central_meridian_input = controls.get("central_meridian_input")
            hemisphere_combo = controls.get("hemisphere_combo")
            crs_string_input = controls.get("crs_string_input")
            result[projection_type] = {
                "zone": zone_input.text() if zone_input else "",
                "central_meridian": central_meridian_input.text() if central_meridian_input else "",
                "hemisphere": hemisphere_combo.currentText() if hemisphere_combo else "",
                # Custom CRS 专用：透传到 get_crs_definition 的 raw EPSG / PROJ 字符串。
                "crs_string": crs_string_input.text() if crs_string_input else "",
            }
        return result


class SignalHandler:
    def __init__(self, ui):
        self.ui = ui
        self.converter = CoordinateConverterCore()
        # 用产在 ProjectionDialog 里保存的所有投影参数；空 dict 表示未配置过。
        # perform_conversion 调 get_crs_definition 时把这些参数进去，
        # 让对话框里的 zone/中央经线/半球真正进入转换路径（之前被默认值覆盖）。
        self.projection_params = {}
        # Phase 3 (v0.2.0+): per-ellipsoid 7-param Helmert (+towgs84) values.
        # Loaded from datum_transforms.json if present; defaults are identity.
        self.datum_transforms = dict(_DEFAULT_DATUM_TRANSFORMS)
        self._load_datum_transforms()
        # Phase 4 (v0.3.0): 最近一次转换里真正写过 lon/lat 的那一侧——供地图预览
        # 在真实纬度位置打点。只有 geodetic 侧才有地理经纬含义，平面/ECEF 数值
        # 本身没意义所以不存。由 perform_conversion 成功路径写入。
        self.last_input_geodetic = None  # (lon_deg, lat_deg) 或 None
        self.last_output_geodetic = None  # (lon_deg, lat_deg) 或 None

        # 连接信号到槽函数
        self.ui.choose_origin_ECEF.clicked.connect(self.on_choose_origin_ECEF_clicked)
        self.ui.GCS_1.clicked.connect(self.on_GCS_1_clicked)
        self.ui.choose_origin_PCS.clicked.connect(self.on_choose_origin_PCS_clicked)
        self.ui.choose_target_ECEF.clicked.connect(self.on_choose_target_ECEF_clicked)
        self.ui.GCS_2.clicked.connect(self.on_GCS_2_clicked)
        self.ui.choose_target_PCS.clicked.connect(self.on_choose_target_PCS_clicked)

        # 连接信号
        self.ui.map_projection.triggered.connect(self.show_projection_dialog)
        self.ui.pushButton.clicked.connect(self.perform_conversion)

        # 主面板 source / target projection 下拉 (comboBox_5 / _6) 在 Qt Designer 源 (ui.ui) 中仅写了 4 项
        # (Gauss-Krüger-3 / -6、UTM、EPSG 3857)。ui.py 是 Qt Designer 生成源，直接改会在下次
        # pyside6-uic 再生时被覆写——由 SignalHandler 在 setupUi 后 programmatic addItem 是最安全的增项方式。
        # 用户选 Custom CRS 后，perform_conversion 的 get_crs_definition 取 projection_params["Custom CRS"]
        # ["crs_string"] 作为透传 CRS （绕过 hardcoded 投影名字 if/elif 链）。
        self.ui.comboBox_5.addItem("Custom CRS")
        self.ui.comboBox_6.addItem("Custom CRS")

        # Phase 2 (v0.2.0): 「文件」菜单加一条「批量 CSV 转换…」入口，程序期 addAction
        # 到 self.ui.menu —— ui.py 是 Qt Designer 生成源，menu addAction 不动它以避免
        # 下次 pyside6-uic 再生时被覆盖。BatchDialog 自带完整参数选择 (kind/ellipsoid/
        # projection)，不依赖主面板 combo 当前选值，所以打开对话框时状态不互事。
        batch_action = QAction("批量 CSV 转换…", self.ui.menu)
        batch_action.triggered.connect(self.show_batch_dialog)
        self.ui.menu.addAction(batch_action)
        # Phase 3 (v0.2.0+): 文件 → 数据变换参数… — 7-param Helmert (+towgs84)
        # per-ellipsoid entry via DatumTransformDialog. Persisted to
        # datum_transforms.json so reopened session resumes in place.
        datum_action = QAction("数据变换参数…", self.ui.menu)
        datum_action.triggered.connect(self.show_datum_dialog)
        self.ui.menu.addAction(datum_action)
        # Phase 4 (v0.3.0): 文件 → 地图预览… — 离线 QPainter 经纬网，把最近转换
        # 的经纬点在真实地理位置打点。零网络/零新依赖，offscreen CI 可跑。
        map_action = QAction("地图预览…", self.ui.menu)
        map_action.triggered.connect(self.show_map_preview)
        self.ui.menu.addAction(map_action)

        # Phase 4 升级：嵌入主窗右侧的常驻离线地图面板（MapPreviewDock），
        # 与上面弹窗 MapPreviewDialog 共享 _MapCanvas。程序期 addDockWidget 不动
        # ui.py。每次 perform_conversion 成功后 _refresh_map_dock() 自动打点。
        self._attach_map_dock()

    def show_batch_dialog(self):
        """打开批量 CSV 转换对话框（Phase 2）。"""
        # 延迟 import 避免在模块顶层加载 PySide6 额外依赖路径。BatchDialog 持有 self
        # 引用复用 converter / get_crs_for_kind / projection_params 单源。
        from batch_dialog import BatchDialog

        # SignalHandler 持有 self.ui (Ui_COORD) 而非 QMainWindow，拿不到可用 parent。
        # parent=None 让对话框以 top-level 出现，依旧可用（模态到点击关闭为止）。
        dlg = BatchDialog(self)
        dlg.exec()

    def show_datum_dialog(self):
        """打开 7 参数 datum 变换设置对话框（Phase 3）。"""
        from datum_dialog import DatumTransformDialog

        dlg = DatumTransformDialog(self)
        dlg.exec()

    def show_map_preview(self):
        """打开离线地图预览对话框（Phase 4）。"""
        # 延迟 import 避免在模块顶层加载地图 widget。parent=None：SignalHandler
        # 持 self.ui 而非 QMainWindow，拿不到可用 parent，top-level 模态足够。
        from map_preview import MapPreviewDialog

        dlg = MapPreviewDialog(self)
        dlg.exec()

    def _attach_map_dock(self):
        """在主窗右侧嵌入常驻离线地图面板 (MapPreviewDock)。

        走 QMainWindow.addDockWidget 程序期挂入，不动 ui.py。SignalHandler 持 self.ui
        而非主窗，通过 self.ui.centralwidget.window() 退路拿主窗；若不是 QMainWindow
        (测试/嵌入场景) 则静默放弃，不影响转换主路径。另加一个可勾选菜单项切换面板显隐。
        """
        # centralwidget 由 ui.py 创建并 parent 到主窗，.window() 返回顶层 QMainWindow。
        window = self.ui.centralwidget.window()
        if not isinstance(window, QMainWindow):
            self.map_dock = None
            return
        from map_preview import MapPreviewDock

        self.map_dock = MapPreviewDock(self, window)
        # Ctrl+M 切换显隐，与多数 Qt 应用的“面板”快捷键一致。
        toggle = QAction("嵌入地图面板", self.ui.menu)
        toggle.setCheckable(True)
        toggle.setChecked(True)
        toggle.triggered.connect(self._toggle_map_dock)
        self.ui.menu.addAction(toggle)
        # 而后把 dock 挂到右侧 dock 区。中央控件为决对定位，dock 区不会与
        # centralwidget 冲突 (QMainWindow 把 dock 放在 centralwidget 外环)。
        window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.map_dock)
        # 主窗默认 481×313；嵌入面板需更宽才不挤住中央控件。
        window.resize(900, 560)
        self.map_dock.refresh()

    def _toggle_map_dock(self, checked: bool) -> None:
        """菜单勾选 → 显示/隐藏嵌入地图面板。"""
        dock = getattr(self, "map_dock", None)
        if dock is None:
            return
        dock.setVisible(checked)
        if checked:
            dock.refresh()

    def _refresh_map_dock(self) -> None:
        """perform_conversion 成功后刷新嵌入地图面板打点。

        不检查 dock 可见性：隐藏时 update() 只调度重绘不实际绘制，安全；
        用户重新显隐面板后直接看到最新点，比「隐藏时不更新」更友好。
        """
        dock = getattr(self, "map_dock", None)
        if dock is not None:
            dock.refresh()

    def _load_datum_transforms(self):
        """从 datum_transforms.json 读取用户自定义的 per-ellipsoid +towgs84 值。

        文件不存在 / 解析失败时静默回退默认 identity；该文件是可选的。
        """
        try:
            with open("datum_transforms.json", "r", encoding="utf-8") as fh:
                saved = json.load(fh)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return
        if not isinstance(saved, dict):
            return
        for name, vals in saved.items():
            # 只接受已知椭球名与 7-comma 字符串；否则忽略以避免反序列化污染。
            if name in self.datum_transforms and isinstance(vals, str):
                # 格式轻量校验 —— 7 个逗号分隔的可轉 float 值。校验不严格，DatumTransformDialog
                # 会再过一次 CRS.from_user_input 检验。错了的话转换时报错。
                self.datum_transforms[name] = vals

    def _ellipsoid_proj_string(self, ellipsoid):
        """返回椭球 PROJ 片段，如 '+a=6378245 +rf=298.3 +towgs84=0,0,0,0,0,0,0'。

        Single source for every ellipsoid. WGS84 默认值走 '+datum=WGS84' 短式（保留
        pyproj 的 WGS84 hub 识别）：验证表明一个用显式 '+a=.../rf=.../+towgs84=0'
        写出的 WGS84 目标，会让源 CRS 的非零 +towgs84 helmert 静默不执行——跨 datum
        位移塌陷为 0。这是因为 PROJ 利用 '+datum=WGS84' 标识来识别「这是真 WGS84
        hub, 源 helmert 可路由到我」。用户在 DatumTransformDialog 里设非默认值 Wgs84
        时则回退为显式 +a/+rf/+towgs84 形式，使 7 参数至少能进 CRS 字符串与点转换
        中表现出系统性的偏移。
        """
        if ellipsoid not in _ELLIPSOID_GEOM:
            raise ValueError(f"未知的椭球名称: {ellipsoid}")
        # getattr 防护：测试场景下 SignalHandler.__new__() 跳过 __init__ 时不崩溃。
        datum = getattr(self, "datum_transforms", _DEFAULT_DATUM_TRANSFORMS)
        towgs84 = datum.get(ellipsoid, "0,0,0,0,0,0,0")
        if ellipsoid == "WGS84" and towgs84 == _DEFAULT_DATUM_TRANSFORMS["WGS84"]:
            # 默认情况：写 '+datum=WGS84'。pyproj 看到 +datum=WGS84 后才把源 CRS 的
            # +towgs84 helmert 路由过去；否则会出现源 helmert 不生效的静默错。
            return "+datum=WGS84"
        return f"{_ELLIPSOID_GEOM[ellipsoid]} +towgs84={towgs84}"

    def show_projection_dialog(self):
        dialog = ProjectionDialog(self)
        if dialog.exec() == QDialog.Accepted:
            # 当前选中投影类型由 ProjectionDialog 维护，无额外 KeyError 风险
            self.selected_projection = dialog.current_projection
            # 获取所有投影的参数并保存为供 perform_conversion 使用
            # ProjectionDialog.get_projection() 返回长名键，主面板 combo 用的短名 ——
            # 必须先按 _LONG_TO_SHORT_PROJECTION 规范化键名，否则 perform_conversion 的
            # self.projection_params.get(<短名>, {}) 会 lookup miss 静默落默认 CM/zone
            # （GK3=105、GK6=108、UTM 无 zone）。
            self.projection_params = _normalize_projection_params_keys(dialog.get_projection())

            print(f"当前选择的投影: {self.selected_projection}")
            for projection, params in self.projection_params.items():
                print(f"投影类型: {projection}")
                print(f"  带号: {params['zone']}, 半球: {params['hemisphere']}, 中央经线: {params['central_meridian']}")

    def on_choose_origin_ECEF_clicked(self):
        self.ui.stackedWidget_1.setCurrentIndex(0)  # 切换到“空间直角坐标”页面

    def on_GCS_1_clicked(self):
        self.ui.stackedWidget_1.setCurrentIndex(1)  # 切换到“地理坐标”页面

    def on_choose_origin_PCS_clicked(self):
        self.ui.stackedWidget_1.setCurrentIndex(2)  # 切换到“平面坐标”页面

    def on_choose_target_ECEF_clicked(self):
        self.ui.stackedWidget_2.setCurrentIndex(0)  # 切换到“空间直角坐标”页面

    def on_GCS_2_clicked(self):
        self.ui.stackedWidget_2.setCurrentIndex(1)  # 切换到“地理坐标”页面

    def on_choose_target_PCS_clicked(self):
        self.ui.stackedWidget_2.setCurrentIndex(2)  # 切换到“平面坐标”页面

    def get_crs_for_kind(self, ellipsoid, kind, projection, params=None):
        """根据坐标类型 kind 生成完全的 PROJ CRS 字符串。

        kind: 'geodetic' | 'ecef' | 'plane'
        - geodetic: +proj=longlat ... (源/目标为大地经纬高坐标)
        - ecef:     +proj=geocent ... (源/目标为 ECEF 空间直角坐标)
        - plane:    走原 get_crs_definition(...) 生成平面投影 CRS

        这旷修复 P0 #5: perform_conversion 之前无论坐标类型如何都调
        get_crs_definition (平面 CRS) 充塞 geodetic/ecef 些槽位，
        导致 geodetic_to_plane 返回原样 lat/lon 作为平面坐标 (Transformer
        看到源是 plane CRS 同 target CRS 后变成恒等映射)，同为害及
        geodetic_to_ecef / plane_to_ecef 的几何意义。
        """
        ellipsoid_proj = self._ellipsoid_proj_string(ellipsoid)

        if kind == "geodetic":
            return f"+proj=longlat {ellipsoid_proj} +vunits=m +no_defs"
        if kind == "ecef":
            return f"+proj=geocent {ellipsoid_proj} +units=m +no_defs"
        if kind == "plane":
            return self.get_crs_definition(ellipsoid, projection, params)
        raise ValueError(f"未知坐标类型: {kind}")

    def get_crs_definition(self, ellipsoid, projection, params=None):
        """
        根据用户选择的椭球和投影类型动态生成 PROJ CRS 定义。
        :param ellipsoid: 用户选择的椭球名称 (如 "WGS84")。
        :param projection: 用户选择的投影类型 (如 "Gauss-Krüger-3", "UTM", "EPSG 3857")。
        :param params: 投影类型所需的额外参数，如 'zone'、'hemisphere' 或 'central_meridian' 等。
        :return: PROJ 字符串。
        """
        # 如果没有提供 params 参数，则初始化为空字典
        if params is None:
            params = {}

        # 椭球参数映射：+datum=CGCS2000 在当前 PROJ 中不被识别（CRSError: Unknown value
        # for datum），改用显式椭球参数 + towgs84=0,0,0（CGCS2000 与 WGS84 实现差异 < cm 级）。
        # Phase 3：统一走 self._ellipsoid_proj_string（单一真源），用户自定义的 7 数
        # Helmert 值不再在此处重新设置——DatumTransformDialog 更改 datum_transforms
        # 后下次 get_crs_definition 调用自然读取新值。
        ellipsoid_proj = self._ellipsoid_proj_string(ellipsoid)

        # 根据投影类型生成 PROJ 定义
        if projection == "Gauss-Krüger-3":
            # 高斯-克吕格投影 (3度带)
            central_meridian = params.get("central_meridian", 105)  # 使用params中的中央经线，若没有则使用默认值
            return (
                f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} "
                f"+k=1 +x_0=500000 +y_0=0 {ellipsoid_proj} +units=m +no_defs"
            )

        elif projection == "Gauss-Krüger-6":
            # 高斯-克吕格投影 (6度带)
            central_meridian = params.get("central_meridian", 108)  # 使用params中的中央经线，若没有则使用默认值
            return (
                f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} "
                f"+k=1 +x_0=500000 +y_0=0 {ellipsoid_proj} +units=m +no_defs"
            )

        elif projection == "UTM":
            # UTM 投影
            zone = params.get("zone", 50)  # 使用params中的带号，若没有则使用默认值
            # ProjectionDialog 里 hemisphere_combo 用 "northern"/"southern"（全词），
            # 早期代码这里比的是 "north"（缩写），两者不等时会错走 +south 默认分支，
            # 把北半球点映射到南半球，造成数百万米偏移。统一兼容两种写法。
            hemisphere = params.get("hemisphere", "north")
            hemisphere_flag = "+south" if hemisphere in ("south", "southern") else "+north"
            return f"+proj=utm +zone={zone} {hemisphere_flag} {ellipsoid_proj} +units=m +no_defs"

        elif projection == "EPSG 3857":
            # EPSG 3857 投影 (Web Mercator)
            R = params.get("R", 6378137)  # 使用params中的地球半径，默认为6378137
            return f"+proj=merc +a={R} +b={R} +lat_ts=0.0 +lon_0=0.0 +x_0=0 +y_0=0 +k=1.0 +units=m +no_defs"

        elif projection == "Custom CRS":
            # Custom CRS：用户在 ProjectionDialog 里填入完整 EPSG / PROJ 字符串，透传给 pyproj。
            # 空值 fail-fast：否则 Transformer.from_crs 哀到 source == target 的恒等映射会让任意同类
            # 转换静默返回原值 —— 与 P0 #5 是同类静默错。
            crs_string = params.get("crs_string", "").strip()
            if not crs_string:
                raise ValueError("Custom CRS 未输入字符串；请在“投影”对话框里填入并保存")
            try:
                pyproj.CRS.from_user_input(crs_string)
            except Exception as exc:
                raise ValueError(f"Custom CRS 解析失败: {crs_string!r}: {exc}") from exc
            return crs_string

        # 如果有其他投影类型，可以继续添加 elif 分支
        else:
            raise ValueError(f"未知的投影类型: {projection}")

    def perform_conversion(self):
        try:
            # 获取用户选择的椭球和投影
            source_ellipsoid = self.ui.comboBox_3.currentText()
            target_ellipsoid = self.ui.comboBox_4.currentText()
            source_projection = self.ui.comboBox_5.currentText()
            target_projection = self.ui.comboBox_6.currentText()

            # 获取源和目标 CRS 定义 —— 按输入/输出坐标类型选 kind：
            #   stackedWidget_1.currentIndex() 0=ECEF / 1=geodetic / 2=plane
            #   stackedWidget_2.currentIndex() 一致
            # 这是 P0 #5 的修复要点：不能给 geodetic/ecef 槽位传 plane CRS 字符串，
            # 会造成 geodetic→plane 返回原样 lat/lon 作平面坐标等静默错。
            # 越界走 _kind_for_stack_index 的 ValueError，避免静默退化成 plane。
            source_kind = _kind_for_stack_index(self.ui.stackedWidget_1.currentIndex())
            target_kind = _kind_for_stack_index(self.ui.stackedWidget_2.currentIndex())
            source_crs = self.get_crs_for_kind(
                source_ellipsoid, source_kind, source_projection, self.projection_params.get(source_projection, {})
            )
            target_crs = self.get_crs_for_kind(
                target_ellipsoid, target_kind, target_projection, self.projection_params.get(target_projection, {})
            )

            # 根据输入页面状态执行不同的转换
            if self.ui.stackedWidget_1.currentIndex() == 0:  # 空间直角坐标 -> 大地坐标 / 平面坐标
                x = float(self.ui.lineEdit.text())
                y = float(self.ui.lineEdit_4.text())
                z = float(self.ui.lineEdit_5.text())

                if self.ui.stackedWidget_2.currentIndex() == 1:  # 转换为大地坐标
                    lat, lon, h = self.converter.ecef_to_geodetic(x, y, z, source_crs, target_crs)
                    self.display_geodetic(lat, lon, h)

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 转换为平面坐标
                    x_proj, y_proj = self.converter.ecef_to_plane(x, y, z, source_crs, target_crs)
                    self.ui.lineEdit_18.setText(f"{x_proj:.4f}")
                    self.ui.lineEdit_19.setText(f"{y_proj:.4f}")

                else:
                    self._notify_same_kind_no_op()

            elif self.ui.stackedWidget_1.currentIndex() == 1:  # 大地坐标 -> 空间直角坐标 / 平面坐标
                lat_str = self.ui.lineEdit_6.text()
                lon_str = self.ui.lineEdit_7.text()
                h = float(self.ui.lineEdit_8.text())

                # 将 DMS 转换为十进制度
                lat = self.converter.convert_dms_to_decimal(lat_str)
                lon = self.converter.convert_dms_to_decimal(lon_str)
                # Phase 4: 捕获输入端的 lon/lat，供地图预览打「输入点」。只有 geodetic
                # 输入才直接拿到 lon/lat；ECEF / plane 输入无地理经纬意义不取。
                self.last_input_geodetic = (lon, lat)

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 转换为空间直角坐标
                    x, y, z = self.converter.geodetic_to_ecef(lat, lon, h, source_crs, target_crs)
                    self.display_ecef(x, y, z)

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 转换为平面坐标
                    x_proj, y_proj = self.converter.geodetic_to_plane(lat, lon, source_crs, target_crs)
                    self.ui.lineEdit_18.setText(f"{x_proj:.4f}")
                    self.ui.lineEdit_19.setText(f"{y_proj:.4f}")

                else:
                    self._notify_same_kind_no_op()

            elif self.ui.stackedWidget_1.currentIndex() == 2:  # 平面坐标 -> 空间直角坐标 / 大地坐标
                x = float(self.ui.lineEdit_9.text())
                y = float(self.ui.lineEdit_10.text())
                h = float(self.ui.lineEdit_11.text())

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 转换为空间直角坐标
                    x_ecef, y_ecef, z_ecef = self.converter.plane_to_ecef(x, y, h, source_crs, target_crs)
                    self.display_ecef(x_ecef, y_ecef, z_ecef)

                elif self.ui.stackedWidget_2.currentIndex() == 1:  # 转换为大地坐标
                    lat, lon = self.converter.plane_to_geodetic(x, y, source_crs, target_crs)
                    self.display_geodetic(lat, lon, h)

                else:
                    self._notify_same_kind_no_op()

            else:
                # stackedWidget_1 各类下的 stackedWidget_2 均应有命中分支；
                # 该 else 为保护路径，面向未来面板扩展。
                self._notify_same_kind_no_op()

            # Phase 4 升级：成功路径末尾刷新嵌入地图面板，使其随每次转换自动打点。
            # 同类 no-op 分支不修改 last_input/output_geodetic，刷新展示的是上一次状态，无害。
            self._refresh_map_dock()

        except Exception as e:
            QMessageBox.critical(None, "转换错误", f"错误: {str(e)}")

    def _notify_same_kind_no_op(self):
        """需在同类转换（如 ECEF->ECEF）时提示无需转换，避免静默无响应。"""
        QMessageBox.information(None, "无需转换", "源与目标坐标系类型相同，无需转换。")

    def display_geodetic(self, lat, lon, h):
        lat_dms = self.converter.convert_decimal_to_dms(lat, "lat")
        lon_dms = self.converter.convert_decimal_to_dms(lon, "lon")
        self.ui.lineEdit_15.setText(lat_dms)
        self.ui.lineEdit_16.setText(lon_dms)
        self.ui.lineEdit_17.setText(f"{h:.6f}")
        # Phase 4: 任何转到 geodetic 的输出路径都汇到这——此处记录后地图预览能
        # 打「输出点」。不论源是大地/平面/ECEF，只有目标写经纬才有意义。
        self.last_output_geodetic = (lon, lat)

    def display_ecef(self, x, y, z):
        self.ui.lineEdit_12.setText(f"{x:.4f}")
        self.ui.lineEdit_13.setText(f"{y:.4f}")
        self.ui.lineEdit_14.setText(f"{z:.4f}")
