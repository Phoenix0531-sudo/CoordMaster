# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""7 参数 Helmert datum 变换设置对话框 (Phase 3, v0.2.0+)。

与 Custom CRS（Phase 1）/ BatchDialog（Phase 2）走同一套「生成源不改、运行期装配」
哲学：Ui 全部 code-built，菜单项 programmatic addAction 到 self.ui.menu，不改 ui.py
（Qt Designer 生成源）。

背后的几何：pyproj 对每条 CRS 的 `+towgs84=<dx,dy,dz,rx,ry,rz,s>` 自动 Video/逆运行
Helmert 7 参数变换，把源 CRS 转换到 WGS84 后再转到目标 CRS。单一源/目标都设了
非零 towgs84 时形成 A → WGS84 → B 的两步链。本项目把每个支持椭球（WGS84 /
CGCS2000 / 北京54 / 国家80）的 towgs84 默认值都设为 `0,0,0,0,0,0,0`（identity），
这与老代码（无 towgs84 = pyproj 不动）几何完全一致；用户在这里填入区域官方发布的
7 参数后即出现真实 datum shift。

约定（PROJ `+towgs84` 顺序，与 ISO position-vector 约定一致）：
    dx, dy, dz   : 平移（米）
    rx, ry, rz   : 旋转（角秒，逆时针为正）
    s            : 尺度变化（ppm）

一键 Validate 会构造一个示例 CRS `+proj=longlat +a=... +rf=... +towgs84=<values>`
丢给 `pyproj.CRS.from_user_input` 解析，确认 PROJ 能接受这组参数后才能保存 —— 不让
非法值落盘造成下次转换时静默走错常数（与 P0 #5 / Phase 2 key-normalization 同类
「静默错」防护对应）。
"""

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from settings import config_path
from signals import _DEFAULT_DATUM_TRANSFORMS, _ELLIPSOID_GEOM

# 七个 Helmert 参数的 (key, label, 单位提示) 顺序，与 PROJ +towgs84 字符串硬对齐。
# 任何调序都会让 +towgs84=dz,dy,dx,... 在 datum_transforms 里被 PROJ 错误地解读为
# (dx, dy, dz, ...) —— 该错误在转换时不会报错，只会静默错位（与 P0 #5 同类）。
_PARAM_ORDER = [
    ("dx", "dx (米)"),
    ("dy", "dy (米)"),
    ("dz", "dz (米)"),
    ("rx", "rx (角秒)"),
    ("ry", "ry (角秒)"),
    ("rz", "rz (角秒)"),
    ("s", "s (ppm)"),
]


class ManualOperationDialog(QDialog):
    """Explicit operation editor. Drafts never alter the active operation."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        text = lambda zh, en: zh if window.signals._current_lang == 'zh' else en
        self.setWindowTitle(text('手动 Helmert', 'Manual Helmert'))
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(12, 10, 12, 10)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        hint = QLabel(text('仅支持未绑定的 WGS84 坐标系，精度未知。必须提供椭球高或空间直角 Z。\n正向由源到目标；逆向使用所填参数的逆变换。',
                           'Unbound WGS84 systems only; accuracy unknown. Ellipsoidal height or Cartesian Z is required.\nForward maps source to target; inverse reverses the entered operation.'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        form = QFormLayout()
        self.mode = QComboBox()
        self.mode.setObjectName("manualMode")
        self.mode.addItems(["标准 CRS / Standard CRS", "手动 Helmert / Manual Helmert"])
        self.direction = QComboBox()
        self.direction.addItem(text('正向：源 → 目标', 'Forward: source → target'), 'forward')
        self.direction.addItem(text('逆向：参数的逆变换', 'Inverse: inverse of parameters'), 'inverse')
        self.convention = QComboBox()
        self.convention.addItem(text('位置向量', 'Position vector'), 'position_vector')
        self.convention.addItem(text('坐标框架', 'Coordinate frame'), 'coordinate_frame')
        from PySide6.QtWidgets import QCheckBox
        self.enabled = QCheckBox(text('明确启用手动七参数', 'Enable manual Helmert'))
        self.enabled.setObjectName("enableManualHelmert")
        self.enabled.setChecked(window.manual_operation is not None)
        self.enabled.toggled.connect(lambda checked: self.mode.setCurrentIndex(int(checked)))
        self.mode.currentIndexChanged.connect(lambda index: self.enabled.setChecked(bool(index)))
        form.addRow(self.enabled)
        self.mode.hide()
        form.addRow(text('方向', 'Direction'), self.direction)
        form.addRow(text('旋转约定', 'Convention'), self.convention)
        layout.addLayout(form)
        self.spins = {}
        from PySide6.QtWidgets import QGroupBox
        for title_zh, title_en, keys in (
            ('平移', 'Translation', ('dx', 'dy', 'dz')),
            ('旋转', 'Rotation', ('rx', 'ry', 'rz')),
            ('尺度', 'Scale', ('s',)),
        ):
            group = QGroupBox(text(title_zh, title_en))
            group_form = QFormLayout(group)
            for key in keys:
                spin = QDoubleSpinBox()
                spin.setObjectName("manual_" + key)
                spin.setRange(-999999, 999999)
                spin.setDecimals(9)
                spin.setButtonSymbols(QDoubleSpinBox.NoButtons)
                unit = 'm' if key in ('dx', 'dy', 'dz') else 'ppm' if key == 's' else 'arcsec'
                group_form.addRow(f'{key} ({unit})', spin)
                self.spins[key] = spin
            layout.addWidget(group)
        convention_hint = QLabel(text(
            '旋转按所选位置向量或坐标框架约定计算；请核对参数来源。',
            'Rotation follows the selected position-vector or coordinate-frame convention; verify the parameter source.'))
        convention_hint.setWordWrap(True)
        layout.addWidget(convention_hint)
        try:
            draft = json.loads(config_path("manual_operation.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            draft = None
        for candidate in (draft, window.manual_operation):
            if not isinstance(candidate, dict):
                continue
            try:
                from core import CoordinateConverterCore
                CoordinateConverterCore().convert_crs(6378137, 0, 0, 4978, 4978, manual=candidate)
                values = {key: float(candidate[key]) for key in self.spins}
                direction = self.direction.findData(candidate['direction'])
                convention = self.convention.findData(candidate['convention'])
                if direction < 0 or convention < 0:
                    continue
            except (ValueError, KeyError, TypeError):
                continue
            for key, spin in self.spins.items():
                spin.setValue(values[key])
            self.direction.setCurrentIndex(direction)
            self.convention.setCurrentIndex(convention)
            break
        self.mode.setCurrentIndex(int(window.manual_operation is not None))
        self.message = QLabel()
        self.message.setWordWrap(True)
        outer.addWidget(self.message)
        buttons = QHBoxLayout()
        save = QPushButton(text('保存参数', 'Save parameters'))
        save.clicked.connect(self.save_parameters)
        buttons.addWidget(save)
        apply = QPushButton(text('应用模式', 'Apply mode'))
        apply.setObjectName("applyManual")
        apply.clicked.connect(self.apply_operation)
        cancel = QPushButton(text('取消', 'Cancel'))
        cancel.clicked.connect(self.reject)
        buttons.addWidget(apply)
        buttons.addWidget(cancel)
        outer.addLayout(buttons)
        self.resize(min(560, window.width()), min(760, window.height()))

    def save_parameters(self):
        spec = {key: spin.value() for key, spin in self.spins.items()}
        spec.update(direction=self.direction.currentData(), convention=self.convention.currentData())
        try:
            from core import CoordinateConverterCore
            CoordinateConverterCore().convert_crs(6378137, 0, 0, 4978, 4978, manual=spec)
            config_path('manual_operation.json').write_text(json.dumps(spec, indent=2), encoding='utf-8')
        except (ValueError, OSError) as exc:
            self.message.setText(str(exc))
            return False
        self.message.setText('参数已保存；当前模式未改变。' if self.window.signals._current_lang == 'zh'
                             else 'Parameters saved; active mode unchanged.')
        return True

    def apply_operation(self):
        spec = {key: spin.value() for key, spin in self.spins.items()}
        spec.update(direction=self.direction.currentData(), convention=self.convention.currentData())
        try:
            from core import CoordinateConverterCore
            CoordinateConverterCore().convert_crs(6378137, 0, 0, 4978, 4978, manual=spec)
            if self.enabled.isChecked():
                from pyproj import CRS
                datum = CRS(4978).datum
                for definition in (self.window.source_crs, self.window.target_crs):
                    crs = CRS.from_user_input(definition)
                    if crs.is_bound or crs.datum != datum:
                        raise ValueError('Manual Helmert requires unbound WGS84 source and target CRS. / 请先选择未绑定 WGS84 源和目标 CRS。')
            config_path("manual_operation.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
        except (ValueError, OSError) as exc:
            self.message.setText(str(exc))
            return
        self.window.manual_operation = spec if self.mode.currentIndex() else None
        self.window._invalidate_result()
        self.window._update_mode_badge()
        self.window.manual_status.setToolTip(
            f"{spec['convention']} · accuracy unknown\nUnbound WGS84 only; ellipsoidal height / Z required\n" +
            ', '.join(f"{key}={spec[key]} {'m' if key in ('dx', 'dy', 'dz') else 'ppm' if key == 's' else 'arcsec'}"
                      for key, _ in _PARAM_ORDER))
        self.accept()


class DatumTransformDialog(QDialog):
    """编辑各椭球的 7 参数 Helmert (+towgs84) 值并持久化到 datum_transforms.json。

    持有 signal_handler 引用，使保存动作直接写 self.signal_handler.datum_transforms
    —— 这是 get_crs_for_kind / get_crs_definition 的单一真源；不在 Dialogue 内部
    重复 ellipsoid_to_proj 字典。
    """

    def __init__(self, signal_handler, parent=None):
        super().__init__(parent)
        self.signal_handler = signal_handler
        self.setWindowTitle(self.text("基准转换参数（七参数 Helmert）", "Datum parameters (7-parameter Helmert)"))
        self.setMinimumWidth(440)
        self._build_ui()
        self._populate_from_current()

    def text(self, zh, en):
        return zh if getattr(self.signal_handler, "_current_lang", "zh") == "zh" else en

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        # 顶部说明
        hint = QLabel(
            self.text(
                "按区域填写已知的 Helmert 七参数（米、角秒、ppm）。\n"
                "全零仅表示用户选择的恒等假设，不证明不同基准等价。\n"
                "需核对参数来源、方向约定、适用区域与精度。",
                "Enter known regional Helmert parameters (m, arcsec, ppm).\n"
                "All zeros are only an identity assumption, not evidence that datums coincide.\n"
                "Verify parameter provenance, convention, area and accuracy.",
            ),
            self,
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # 椭球下拉
        row = QHBoxLayout()
        row.addWidget(QLabel(self.text("椭球 / 基准：", "Ellipsoid / datum:")))
        self.ellipsoid_combo = QComboBox(self)
        for name in _ELLIPSOID_GEOM:
            self.ellipsoid_combo.addItem(name)
        self.ellipsoid_combo.currentTextChanged.connect(self._on_ellipsoid_changed)
        row.addWidget(self.ellipsoid_combo, 1)
        layout.addLayout(row)

        # 7 个 QDoubleSpinBox + 标签
        form = QFormLayout()
        self.spins = {}
        for key, label in _PARAM_ORDER:
            spin = QDoubleSpinBox(self)
            spin.setRange(-1e7, 1e7)
            # 精度：dx/dy/dz 米级、rx/ry/rz 角秒级、s ppm 级第三位。
            spin.setDecimals(6)
            spin.setSingleStep(1.0)
            spin.setAlignment(Qt.AlignRight)
            translated = label if self.text(True, False) else label.replace("米", "m").replace("角秒", "arcsec")
            form.addRow(translated, spin)
            self.spins[key] = spin
        layout.addLayout(form)

        # 按钮
        btn_row = QHBoxLayout()
        btn_validate = QPushButton(self.text("校验", "Validate"), self)
        btn_validate.clicked.connect(self._validate)
        btn_reset = QPushButton(self.text("设为零（仅作假设）", "Set to zero (assumption)"), self)
        btn_reset.clicked.connect(self._reset_current)
        btn_ok = QPushButton(self.text("保存并关闭", "Save and close"), self)
        btn_ok.clicked.connect(self._save_and_accept)
        btn_cancel = QPushButton(self.text("取消", "Cancel"), self)
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_validate)
        btn_row.addWidget(btn_reset)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_ok)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    # 数据 <-> UI
    # ------------------------------------------------------------------
    def _current_towgs84_string(self):
        return ",".join(f"{self.spins[k].value()}" for k, _ in _PARAM_ORDER)

    def _populate_from_current(self):
        """从 signal_handler.datum_transforms 载入选中椭球的当前 7 值到 spinbox。"""
        name = self.ellipsoid_combo.currentText()
        raw = self.signal_handler.datum_transforms.get(name, _DEFAULT_DATUM_TRANSFORMS[name])
        try:
            parts = [float(v) for v in raw.split(",")]
        except (ValueError, AttributeError):
            parts = [0.0] * 7
        if len(parts) != 7:
            parts = [0.0] * 7
        for (key, _), val in zip(_PARAM_ORDER, parts):
            self.spins[key].setValue(val)

    def _on_ellipsoid_changed(self, _name):
        self._populate_from_current()

    def _reset_current(self):
        for key, _ in _PARAM_ORDER:
            self.spins[key].setValue(0.0)

    # ------------------------------------------------------------------
    # Validate / Save
    # ------------------------------------------------------------------
    def _validate(self):
        name = self.ellipsoid_combo.currentText()
        towgs84 = self._current_towgs84_string()
        sample = f"+proj=longlat {_ELLIPSOID_GEOM[name]} +towgs84={towgs84} +vunits=m +no_defs"
        try:
            import pyproj

            pyproj.CRS.from_user_input(sample)
        except Exception as exc:
            QMessageBox.critical(self, self.text("校验", "Validate"), self.text(f"PROJ 解析失败:\n{exc}\n\nCRS = {sample}", f"PROJ could not parse CRS:\n{exc}\n\nCRS = {sample}"))
            return False
        QMessageBox.information(self, self.text("校验", "Validate"), self.text(f"PROJ 接受这组参数:\n{name} +towgs84={towgs84}", f"PROJ parsed the parameters:\n{name} +towgs84={towgs84}"))
        return True

    def _save_and_accept(self):
        """把当前椭球的 7 值写回 signal_handler.datum_transforms 并落盘。"""
        # 先 Validate —— 避免落盘非法值导致下次转换静默走错常数。
        if not self._validate():
            return
        name = self.ellipsoid_combo.currentText()
        towgs84 = self._current_towgs84_string()
        self.signal_handler.datum_transforms[name] = towgs84
        try:
            with open(config_path("datum_transforms.json"), "w", encoding="utf-8") as fh:
                json.dump(self.signal_handler.datum_transforms, fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            QMessageBox.warning(self, self.text("保存", "Save"), self.text(f"无法写入 datum_transforms.json:\n{exc}\n本次会话内仍生效。", f"Cannot save datum_transforms.json:\n{exc}\nChanges remain in this session."))
            return
        self.accept()
