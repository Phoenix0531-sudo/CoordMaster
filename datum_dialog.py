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
    QVBoxLayout,
)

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


class DatumTransformDialog(QDialog):
    """编辑各椭球的 7 参数 Helmert (+towgs84) 值并持久化到 datum_transforms.json。

    持有 signal_handler 引用，使保存动作直接写 self.signal_handler.datum_transforms
    —— 这是 get_crs_for_kind / get_crs_definition 的单一真源；不在 Dialogue 内部
    重复 ellipsoid_to_proj 字典。
    """

    def __init__(self, signal_handler, parent=None):
        super().__init__(parent)
        self.signal_handler = signal_handler
        self.setWindowTitle("数据变换参数 (7 参数 Helmert)")
        self.setMinimumWidth(440)
        self._build_ui()
        self._populate_from_current()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        # 顶部说明
        hint = QLabel(
            "每个椭球设一组 7 参数 Helmert (+towgs84)。\n"
            "默认全 0 = 与 WGS84 重合（无 datum shift）。\n"
            "填写区域官方发布参数后，源/目标椭球不同时会出现真实 datum 变换。\n"
            "pyproj 自动 A → WGS84 → B 走两步链。",
            self,
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # 椭球下拉
        row = QHBoxLayout()
        row.addWidget(QLabel("椭球:"))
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
            form.addRow(label, spin)
            self.spins[key] = spin
        layout.addLayout(form)

        # 按钮
        btn_row = QHBoxLayout()
        btn_validate = QPushButton("Validate", self)
        btn_validate.clicked.connect(self._validate)
        btn_reset = QPushButton("重置本椭球为 0", self)
        btn_reset.clicked.connect(self._reset_current)
        btn_ok = QPushButton("保存并关闭", self)
        btn_ok.clicked.connect(self._save_and_accept)
        btn_cancel = QPushButton("取消", self)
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
            QMessageBox.critical(self, "Validate", f"PROJ 解析失败:\n{exc}\n\nCRS = {sample}")
            return False
        QMessageBox.information(self, "Validate", f"PROJ 接受这组参数:\n{name} +towgs84={towgs84}")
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
            with open("datum_transforms.json", "w", encoding="utf-8") as fh:
                json.dump(self.signal_handler.datum_transforms, fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            QMessageBox.warning(self, "保存", f"无法写入 datum_transforms.json:\n{exc}\n本次会话内仍生效。")
            return
        self.accept()
