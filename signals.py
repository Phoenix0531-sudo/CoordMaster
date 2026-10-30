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

from core import (
    CoordinateConverterCore,
)
from core import (
    crs_definition as _core_crs_definition,
)
from core import (
    crs_for_kind as _core_crs_for_kind,
)
from core import (
    ellipsoid_proj_string as _core_ellipsoid_proj_string,
)
from settings import config_path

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


class AppliedProjectionDialog(QDialog):
    """Generate and explicitly apply a CRS to one selected side."""

    def __init__(self, window):
        super().__init__(window)
        from PySide6.QtWidgets import QFormLayout, QPlainTextEdit, QSpinBox
        self.window = window
        self.text = lambda zh, en: zh if window.signals._current_lang == 'zh' else en
        self.setWindowTitle(self.text('投影 CRS', 'Projection CRS'))
        self.resize(640, 520)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.side = QComboBox()
        self.side.setObjectName("projectionSide")
        self.side.addItems([self.text('源', 'Source'), self.text('目标', 'Target')])
        self.side.setCurrentIndex(1)
        self.projection = QComboBox()
        self.projection.setObjectName("projectionType")
        self.projection.addItems(["UTM", "Gauss-Krüger-3", "Gauss-Krüger-6", "Custom CRS"])
        self.zone = QSpinBox()
        self.zone.setObjectName("projectionZone")
        self.zone.setRange(1, 120)
        self.zone.setValue(50)
        self.hemisphere = QComboBox()
        self.hemisphere.addItems(["north", "south"])
        self.definition = QPlainTextEdit(window.target_crs)
        self.definition.setObjectName("projectionDefinition")
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setObjectName("projectionPreview")
        form.addRow(self.text('应用侧', 'Apply to'), self.side)
        form.addRow(self.text('投影', 'Projection'), self.projection)
        form.addRow(self.text('带号', 'Zone'), self.zone)
        form.addRow(self.text('UTM 半球', 'Hemisphere'), self.hemisphere)
        layout.addLayout(form)
        hint = QLabel(self.text(
            '生成基准 WGS84；GK 假东距 500000 m，无带号前缀。\n中央经线：GK3 = 带号 × 3°；GK6 = 带号 × 6° − 3°。\n自定义支持 EPSG / WKT / PROJ；应用后修改所选侧实际 CRS。',
            'WGS84; GK false easting 500000 m, no zone prefix.\nCentral meridian: GK3 = zone × 3°; GK6 = zone × 6° − 3°.\nCustom: EPSG / WKT / PROJ. Apply changes the selected CRS.'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addWidget(self.definition)
        self.preview.setMaximumHeight(130)
        layout.addWidget(self.preview)
        self.full_definition = QPlainTextEdit()
        self.full_definition.setReadOnly(True)
        self.full_definition.setMaximumHeight(150)
        self.full_definition.hide()
        details = QPushButton(self.text('完整 WKT 定义', 'Full WKT definition'))
        details.setCheckable(True)
        details.toggled.connect(self.full_definition.setVisible)
        layout.addWidget(details)
        layout.addWidget(self.full_definition)
        row = QHBoxLayout()
        validate = QPushButton(self.text('校验与预览', 'Validate and preview'))
        validate.clicked.connect(self.validate_crs)
        apply = QPushButton(self.text('应用并关闭', 'Apply and close'))
        apply.setObjectName("applyProjection")
        apply.clicked.connect(self.apply_crs)
        cancel = QPushButton(self.text('取消', 'Cancel'))
        cancel.clicked.connect(self.reject)
        for button in (validate, apply, cancel):
            row.addWidget(button)
        layout.addLayout(row)
        self.form = form
        self.projection.currentIndexChanged.connect(self._update_mode)
        self._update_mode()
        self.side.currentIndexChanged.connect(lambda: self.definition.setPlainText(
            window.source_crs if self.side.currentIndex() == 0 else window.target_crs))

    def _update_mode(self):
        kind = self.projection.currentText()
        custom = kind == 'Custom CRS'
        self.definition.setVisible(custom)
        self.form.setRowVisible(self.zone, not custom)
        self.form.setRowVisible(self.hemisphere, kind == 'UTM')
        if kind.endswith('-6') and self.zone.value() > 30:
            self.zone.setValue(20)
        elif kind in ('UTM', 'Gauss-Krüger-3') and self.zone.value() > 60:
            self.zone.setValue(50)
        self.validate_crs()

    def generated_definition(self):
        kind = self.projection.currentText()
        zone = self.zone.value()
        if kind == "Custom CRS":
            definition = self.definition.toPlainText().strip()
        elif kind == "UTM":
            if zone > 60:
                raise ValueError("UTM zone must be 1..60")
            definition = f"EPSG:{(32600 if self.hemisphere.currentIndex() == 0 else 32700) + zone}"
        else:
            width = 3 if kind.endswith('-3') else 6
            meridian = zone * width - (3 if width == 6 else 0)
            if meridian > 180:
                raise ValueError("Generated central meridian must be within -180..180 degrees")
            definition = _core_crs_definition("WGS84", kind, {"central_meridian": meridian})
        crs = pyproj.CRS.from_user_input(definition)
        if crs.is_compound or not (crs.is_projected or crs.is_geographic or crs.is_geocentric):
            raise ValueError("Unsupported coordinate system")
        return definition, crs

    def validate_crs(self):
        try:
            definition, crs = self.generated_definition()
            self.preview.setPlainText(f"{definition}\n{crs.name}")
            self.full_definition.setPlainText(crs.to_wkt(pretty=True))
            return definition
        except (ValueError, pyproj.exceptions.CRSError) as exc:
            self.preview.setPlainText(str(exc))
            return None

    def apply_crs(self):
        definition = self.validate_crs()
        if definition is None:
            return
        if self.side.currentIndex() == 0:
            self.window.source_crs = definition
        else:
            self.window.target_crs = definition
        self.window._sync_crs()
        self.accept()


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
        self.zh = getattr(parent, "_current_lang", "zh") == "zh"
        if isinstance(parent, QWidget):
            super().__init__(parent)
        else:
            super().__init__(None)

        self.setWindowTitle(self._tr("选择地图投影", "Projection parameters"))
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
            zone_label = QLabel(self._tr("带号：", "Zone:"))
            zone_input = QLineEdit(page)
            central_meridian_label = QLabel(self._tr("中央经线（度）：", "Central meridian (degrees):"))
            central_meridian_input = QLineEdit(page)
            central_meridian_input.setReadOnly(True)

            page_layout.addWidget(zone_label)
            page_layout.addWidget(zone_input)
            page_layout.addWidget(central_meridian_label)
            page_layout.addWidget(central_meridian_input)

            hemisphere_combo = None
            if projection == "UTM":
                hemisphere_label = QLabel(self._tr("半球：", "Hemisphere:"))
                hemisphere_combo = QComboBox(page)
                hemisphere_combo.addItems(["northern", "southern"])
                page_layout.addWidget(hemisphere_label)
                page_layout.addWidget(hemisphere_combo)

            calc_button = QPushButton(self._tr("计算中央经线", "Calculate central meridian"), page)
            page_layout.addWidget(calc_button)
            calc_button.clicked.connect(self.calculate_central_meridian)

            save_button = QPushButton(self._tr("保存设置", "Save settings"), page)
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
        custom_intro = QLabel(self._tr(
            "输入 EPSG 编号、PROJ 定义或 WKT。使用校验检查格式后再保存。",
            "Enter an EPSG code, PROJ definition or WKT. Validate before saving."
        ))
        custom_intro.setWordWrap(True)
        custom_input = QLineEdit(custom_page)
        custom_input.setPlaceholderText("EPSG:4326")
        custom_validate_btn = QPushButton(self._tr("校验", "Validate"), custom_page)
        custom_validate_btn.clicked.connect(self._validate_custom_crs)
        custom_save_btn = QPushButton(self._tr("保存设置", "Save settings"), custom_page)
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

    def _tr(self, zh, en):
        return zh if self.zh else en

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
                QMessageBox.warning(self, self._tr("带号越界", "Invalid zone"), self._tr(f"UTM 带号应为 1..60，当前为 {zone}", f"UTM zone must be 1..60, got {zone}"))
                return
        elif zone <= 0:
            QMessageBox.warning(self, self._tr("带号越界", "Invalid zone"), self._tr(f"高斯-克吕格带号应为正整数，当前为 {zone}", f"Gauss-Krüger zone must be positive, got {zone}"))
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
            QMessageBox.information(self, self._tr("提示", "Information"), self._tr("该投影类型无需额外参数", "This projection requires no additional parameters."))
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
            file_path = config_path("projection_settings.json")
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
        file_path = config_path("projection_settings.json")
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
            QMessageBox.warning(self, self._tr("校验", "Validate"), self._tr("请先输入 CRS 定义", "Enter a CRS definition first."))
            return
        try:
            crs = pyproj.CRS.from_user_input(text)
        except Exception as exc:  # pyproj.CRSError 等等，加项目不依赖具体异常类型
            QMessageBox.critical(self, self._tr("校验失败", "Validation failed"), self._tr(f"PROJ 解析失败：\n  {text}\n\n错误: {exc}", f"PROJ could not parse:\n  {text}\n\nError: {exc}"))
            return
        QMessageBox.information(
            self,
            self._tr("校验通过", "Validation succeeded"),
            self._tr(
                f"PROJ 解析成功：\n类型：{crs.type_name}\n轴数：{len(crs.axis_info)}\n定义：{text}",
                f"PROJ parsed the CRS:\nType: {crs.type_name}\nAxes: {len(crs.axis_info)}\nDefinition: {text}",
            ),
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
        # P0 修复：平面源页 input_PCS 只设计了 x/y 两个输入（lineEdit_9/10），
        # 但 perform_conversion 读 self.ui.lineEdit_11 作高程 h —— 缺该字段时 GUI 选
        # 「平面坐标」作源点会 AttributeError 直接崩。ui.py 是 Designer 生成不可改，
        # 这里程序期补一个高程输入行到 input_PCS 页面，并 setattr 让 perform_conversion
        # 的 attr 访问路径能取到。默认 "0" 与此前隐式期望一致。
        self._inject_plane_height_field()

    def _inject_plane_height_field(self):
        """给平面源页 input_PCS 补一个「高程 h(m)」输入行。

        ui.py 的 input_PCS 只放了 lineEdit_9(x) / lineEdit_10(y)，没有高程字段；
        但 perform_conversion 读 self.ui.lineEdit_11 作 h。我们程序期建一个
        QLabel + QLineEdit，setObjectName("lineEdit_11") 并 setattr 到 self.ui，
        加到 input_PCS 的 verticalLayout_7。默认 "0" —— 平面坐标无高程时取 0 恰好
        与之前隐式期望一致，避免老调用者拿到空字符串 float() 崩。
        """
        page = self.ui.input_PCS
        row = QHBoxLayout()
        lbl = QLabel("高程 h(m):", page)
        edit = QLineEdit(page)
        edit.setObjectName("lineEdit_11")
        edit.setText("0")
        row.addWidget(lbl)
        row.addWidget(edit)
        self.ui.verticalLayout_7.addLayout(row)
        # 让 self.ui.lineEdit_11 这个 attr 访问路径能取到（与 setupUi 显式赋同名）。
        setattr(self.ui, "lineEdit_11", edit)
        # i18n (v0.4): 设置 → 语言/Language 子菜单，带 EN/ZH 两个 checkable action。
        # ui.py 不可改，这里程序期 addMenu 到 self.ui.menu_2（设置菜单）。
        # 默认跟随系统 locale 或持久化的 language.json；用户切换后立即 apply_language。
        self._current_lang = "zh"
        self._wire_language_menu()
        from i18n import apply_language, load_pref

        self._current_lang = load_pref()
        apply_language(self.ui, self._current_lang)

    def _wire_language_menu(self):
        """在「设置」菜单末尾加一个「语言/Language」子菜单，含 EN/ZH 两个 checkable 项。"""
        from PySide6.QtGui import QAction

        from i18n import apply_language, save_pref

        settings_menu = self.ui.menu_2
        lang_menu = settings_menu.addMenu("语言/Language")
        act_en = QAction("English", lang_menu, checkable=True)
        act_zh = QAction("中文", lang_menu, checkable=True)
        lang_menu.addAction(act_en)
        lang_menu.addAction(act_zh)

        def _set(lang, checked_act):
            self._current_lang = lang
            apply_language(self.ui, lang)
            act_en.setChecked(lang == "en")
            act_zh.setChecked(lang == "zh")
            save_pref(lang)
            window = self.ui.centralwidget.window()
            if hasattr(window, "_apply_product_language"):
                window._apply_product_language()

        act_en.triggered.connect(lambda: _set("en", act_en))
        act_zh.triggered.connect(lambda: _set("zh", act_zh))
        act_en.setChecked(self._current_lang == "en")
        act_zh.setChecked(self._current_lang == "zh")

    def show_batch_dialog(self):
        """打开批量 CSV 转换对话框（Phase 2）。"""
        # 延迟 import 避免在模块顶层加载 PySide6 额外依赖路径。BatchDialog 持有 self
        # 引用复用 converter / get_crs_for_kind / projection_params 单源。
        from batch_dialog import BatchDialog

        dlg = BatchDialog(self, self.ui.centralwidget.window())
        dlg.exec()

    def show_datum_dialog(self):
        """打开 7 参数 datum 变换设置对话框（Phase 3）。"""
        from datum_dialog import DatumTransformDialog, ManualOperationDialog

        window = self.ui.centralwidget.window()
        dlg = ManualOperationDialog(window) if hasattr(window, "manual_operation") else DatumTransformDialog(self)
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
        toggle.setChecked(False)
        self.map_toggle_action = toggle
        self.map_dock.visibilityChanged.connect(toggle.setChecked)
        toggle.triggered.connect(self._toggle_map_dock)
        self.ui.menu.addAction(toggle)
        # Dock remains independently resizable; Designer owns the main window size.
        window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.map_dock)
        self.map_dock.refresh()

    def _toggle_map_dock(self, checked: bool) -> None:
        """菜单勾选 → 显示/隐藏嵌入地图面板。"""
        dock = getattr(self, "map_dock", None)
        if dock is None:
            return
        dock.setVisible(checked)
        if checked:
            dock.refresh()
            from PySide6.QtCore import QTimer
            window = dock.window()
            QTimer.singleShot(0, lambda: window.resizeDocks(
                [dock], [int(window.height() * 0.38)], Qt.Vertical) if dock.isVisible() else None)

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
            with open(config_path("datum_transforms.json"), "r", encoding="utf-8") as fh:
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
        """返回椭球 PROJ 片段（委托 core.ellipsoid_proj_string：单一真源）。

        getattr 防护 datum_transforms：测试里 SignalHandler.__new__() 跳过 __init__
        时不崩溃——传 _DEFAULT_DATUM_TRANSFORMS 底线。WGS84 默认走 '+datum=WGS84'
        短式以保留 pyproj 的 WGS84 hub 路由（详见 core.ellipsoid_proj_string）。
        """
        return _core_ellipsoid_proj_string(ellipsoid, getattr(self, "datum_transforms", _DEFAULT_DATUM_TRANSFORMS))

    def show_projection_dialog(self):
        window = self.ui.centralwidget.window()
        if hasattr(window, "source_crs"):
            AppliedProjectionDialog(window).exec()
            return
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
        """根据坐标类型 kind 生成完整 PROJ CRS 字符串（委托 core.crs_for_kind：单一真源）。

        kind: 'geodetic' | 'ecef' | 'plane'
        详见 core.crs_for_kind——P0 #5 的核心修复：源/目标必须用与各自坐标类型一致的 CRS。
        """
        return _core_crs_for_kind(
            ellipsoid, kind, projection, params, getattr(self, "datum_transforms", _DEFAULT_DATUM_TRANSFORMS)
        )

    def get_crs_definition(self, ellipsoid, projection, params=None):
        """根据椭球 + 投影 + 参数生成平面投影 PROJ CRS（委托 core.crs_definition：单一真源）。

        详见 core.crs_definition。DatumTransformDialog 改 datum_transforms 后
        下次调用自然读取新值。
        """
        return _core_crs_definition(
            ellipsoid, projection, params, getattr(self, "datum_transforms", _DEFAULT_DATUM_TRANSFORMS)
        )

    def perform_conversion(self):
        try:
            # 获取用户选择的椭球和投影
            source_ellipsoid = list(_ELLIPSOID_GEOM)[self.ui.comboBox_3.currentIndex()]
            target_ellipsoid = list(_ELLIPSOID_GEOM)[self.ui.comboBox_4.currentIndex()]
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
                lat = self.converter.parse_angle(lat_str, "lat")
                lon = self.converter.parse_angle(lon_str, "lon")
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
