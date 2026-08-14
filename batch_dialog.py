# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""批量 CSV 坐标转换对话框 (Phase 2, v0.2.0)。

UI 全部 code-built，不动 Qt Designer 生成的 ui.py。跟 Custom CRS 在 SignalHandler
里 programmatic addItem 走同一套「生成源不改、运行期装配」哲学。

转换路径直接走 core.convert_point 的纯数学 dispatch —— 不经过 perform_conversion
那条 UI 路径（后者读一堆 lineEdit + DMS 解析，跟 CSV 的十进制列模型不匹配）。

CRS 字符串与 projection_params 由主窗口 SignalHandler 持有，BatchDialog 复用之，
避免 ellipsoid_to_proj / get_crs_definition 的逻辑在两处重复（如果重复，新增投影或
改 ellipsoid 参数会有人在另一边忘记同步）。

输入 / 输出 CSV 约定：
  - 三列十进制数 x, y, z (ecef: X/Y/Z；geodetic: lat, lon, h；plane: x, y, h)
  - 首行可选 header (x/y/z 大小写不敏感) — 识别后跳过
  - 平面目标输出 2 列 (无高程意义)；ecef / geodetic 目标输出 3 列
  - 同类源/目标 -> 整批提前拒绝 (core.convert_point 已 raise, 这里在 GUI 提示)
"""

import csv
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

# 主面板 source/target kind 下拉的固定项顺序（与 stackedWidget_1/2 的页索引语义对齐：
# 0=ECEF, 1=geodetic, 2=plane）。下拉 value 是 kind 字符串, 不是显示文字。
_KIND_LABELS = [
    ("ecef", "ECEF（空间直角 X/Y/Z）"),
    ("geodetic", "Geodetic（大地 lat/lon/h, 十进制度）"),
    ("plane", "Plane（平面 x/y + h）"),
]

# 主面板 ellipsoid combo (comboBox_3/4) 的固定项 —— 与 SignalHandler.get_crs_for_kind
# 的 ellipsoid_to_proj 字典严格对齐。新增椭球要两边同步，否则 get_crs_for_kind 会 raise。
_ELLIPSOIDS = ["WGS84", "CGCS2000", "北京54", "国家80"]

# 主面板 projection combo (comboBox_5/6) 的项。Custom CRS 是 v0.2.0 Phase 1 新增的，
# SignalHandler.__init__ 会 programmatic addItem 把它加进去；这里列出是为了 BatchDialog
# 的下拉独立拥有完整 list（BatchDialog 不读主窗口 combo 的 currentText，它让用户独立选）。
_PROJECTIONS = [
    "Gauss-Krüger-3",
    "Gauss-Krüger-6",
    "UTM",
    "EPSG 3857",
    "Custom CRS",
]


class BatchDialog(QDialog):
    """批量 CSV 坐标转换对话框。

    持有主窗口 signal_handler 引用以复用其 converter / get_crs_for_kind /
    projection_params —— 唯一真源, 不在 BatchDialog 里复制 ellipsoid_to_proj 字典。
    """

    def __init__(self, signal_handler, parent=None):
        super().__init__(parent)
        self.signal_handler = signal_handler
        self.setWindowTitle("批量 CSV 坐标转换")
        self.setMinimumWidth(560)
        self._build_ui()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self):
        layout = QVBoxLayout(self)

        # ---- 参数区 (Form) ----
        form = QFormLayout()

        self.src_kind_combo = QComboBox(self)
        self.tgt_kind_combo = QComboBox(self)
        for label, text in _KIND_LABELS:
            self.src_kind_combo.addItem(text, label)
            self.tgt_kind_combo.addItem(text, label)
        # 默认 geodetic -> plane (最常见批量任务: 一批控制点经纬高 -> 投影坐标)
        self.src_kind_combo.setCurrentIndex(1)
        self.tgt_kind_combo.setCurrentIndex(2)
        form.addRow("源坐标类型:", self.src_kind_combo)
        form.addRow("目标坐标类型:", self.tgt_kind_combo)

        self.src_ellipsoid_combo = QComboBox(self)
        self.tgt_ellipsoid_combo = QComboBox(self)
        for e in _ELLIPSOIDS:
            self.src_ellipsoid_combo.addItem(e)
            self.tgt_ellipsoid_combo.addItem(e)
        form.addRow("源椭球:", self.src_ellipsoid_combo)
        form.addRow("目标椭球:", self.tgt_ellipsoid_combo)

        self.src_projection_combo = QComboBox(self)
        self.tgt_projection_combo = QComboBox(self)
        for p in _PROJECTIONS:
            self.src_projection_combo.addItem(p)
            self.tgt_projection_combo.addItem(p)
        form.addRow("源投影:", self.src_projection_combo)
        form.addRow("目标投影:", self.tgt_projection_combo)

        # 投影参数仅当源/目标 kind == plane 时有意义；kind != plane 时 projection
        # 依旧由 get_crs_for_kind 接收但内部走 longlat/geocent 分支忽略它 —— 无需禁用。
        layout.addLayout(form)

        # ---- 文件区 ----
        file_row1 = QHBoxLayout()
        self.input_path_edit = QLineEdit(self)
        self.input_path_edit.setPlaceholderText("输入 CSV：三列 x, y, z（十进制）")
        btn_pick_input = QPushButton("选择输入…", self)
        btn_pick_input.clicked.connect(self._pick_input)
        file_row1.addWidget(QLabel("输入 CSV:"))
        file_row1.addWidget(self.input_path_edit, 1)
        file_row1.addWidget(btn_pick_input)
        layout.addLayout(file_row1)

        file_row2 = QHBoxLayout()
        self.output_path_edit = QLineEdit(self)
        self.output_path_edit.setPlaceholderText("输出 CSV 路径（会被覆盖）")
        btn_pick_output = QPushButton("选择输出…", self)
        btn_pick_output.clicked.connect(self._pick_output)
        file_row2.addWidget(QLabel("输出 CSV:"))
        file_row2.addWidget(self.output_path_edit, 1)
        file_row2.addWidget(btn_pick_output)
        layout.addLayout(file_row2)

        # ---- 进度 + 状态 ----
        self.progress = QProgressBar(self)
        self.progress.setRange(0, 1)
        layout.addWidget(self.progress)

        self.status_label = QLabel("待执行", self)
        self.status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.status_label)

        # ---- 执行 / 关闭 ----
        btn_row = QHBoxLayout()
        self.convert_btn = QPushButton("开始转换", self)
        self.convert_btn.clicked.connect(self._run)
        btn_close = QPushButton("关闭", self)
        btn_close.clicked.connect(self.reject)
        btn_row.addStretch(1)
        btn_row.addWidget(self.convert_btn)
        btn_row.addWidget(btn_close)
        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    # 文件选择
    # ------------------------------------------------------------------
    def _pick_input(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择输入 CSV", "", "CSV Files (*.csv);;All Files (*)")
        if path:
            self.input_path_edit.setText(path)

    def _pick_output(self):
        path, _ = QFileDialog.getSaveFileName(self, "选择输出 CSV", "", "CSV Files (*.csv);;All Files (*)")
        if path:
            self.output_path_edit.setText(path)

    # ------------------------------------------------------------------
    # 执行
    # ------------------------------------------------------------------
    def _run(self):
        in_path = self.input_path_edit.text().strip()
        out_path = self.output_path_edit.text().strip()
        if not in_path or not os.path.isfile(in_path):
            QMessageBox.warning(self, "输入", "请选择有效的输入 CSV 文件。")
            return
        if not out_path:
            QMessageBox.warning(self, "输出", "请指定输出 CSV 路径。")
            return

        src_kind = self.src_kind_combo.currentData()
        tgt_kind = self.tgt_kind_combo.currentData()
        src_ell = self.src_ellipsoid_combo.currentText()
        tgt_ell = self.tgt_ellipsoid_combo.currentText()
        src_proj = self.src_projection_combo.currentText()
        tgt_proj = self.tgt_projection_combo.currentText()

        if src_kind == tgt_kind:
            QMessageBox.information(self, "无需转换", "源与目标坐标系类型相同，无需转换。")
            return

        # CRS 字符串与 projection_params 复用主窗口真源 —— 注意 params 用短名 key
        # (与 perform_conversion 一致)。BatchDialog 不自己持有 projection_params，用户在
        # ProjectionDialog 里设的 zone/CM/hemisphere/Custom CRS 字符串会透传到此处。
        params = self.signal_handler.projection_params
        try:
            src_crs = self.signal_handler.get_crs_for_kind(src_ell, src_kind, src_proj, params.get(src_proj, {}))
            tgt_crs = self.signal_handler.get_crs_for_kind(tgt_ell, tgt_kind, tgt_proj, params.get(tgt_proj, {}))
        except Exception as exc:
            QMessageBox.critical(self, "CRS 错误", f"无法构造 CRS: {exc}")
            return

        converter = self.signal_handler.converter

        # 先数行数用于进度条 (可能很大但 CSV 控制点表通常 ≤ 几万行, 不会再扫一遍是可接受的)。
        try:
            with open(in_path, newline="", encoding="utf-8") as fh:
                total_rows = sum(1 for _ in fh)
        except OSError as exc:
            QMessageBox.critical(self, "读文件", f"无法读输入文件: {exc}")
            return

        self.progress.setRange(0, max(total_rows, 1))
        converted = 0
        skipped = 0

        try:
            with (
                open(in_path, newline="", encoding="utf-8") as fin,
                open(out_path, "w", newline="", encoding="utf-8") as fout,
            ):
                reader = csv.reader(fin)
                writer = csv.writer(fout)
                for i, row in enumerate(reader):
                    self.progress.setValue(i + 1)
                    if not row or all(not c.strip() for c in row):
                        skipped += 1
                        continue
                    # 首行 header 识别 (x/y/z 大小写不敏感, 允许常见别名 lat/lon/h, X/Y/Z)
                    if i == 0:
                        cells = [c.strip().lower() for c in row]
                        if all(
                            c in {"x", "y", "z", "lat", "lon", "h", "latitude", "longitude", "height"} for c in cells
                        ):
                            skipped += 1
                            continue
                    if len(row) < 3:
                        skipped += 1
                        continue
                    try:
                        x = float(row[0])
                        y = float(row[1])
                        z = float(row[2])
                    except ValueError:
                        skipped += 1
                        continue
                    try:
                        result = converter.convert_point(x, y, z, src_kind, tgt_kind, src_crs, tgt_crs)
                    except Exception as exc:
                        skipped += 1
                        # 单点失败不终止整批 (e.g. 某行超带号范围); 状态条会汇总。
                        continue
                    writer.writerow([f"{v:.6f}" for v in result])
                    converted += 1
        except Exception as exc:
            QMessageBox.critical(self, "转换", f"批量转换失败: {exc}")
            return

        self.status_label.setText(f"完成: 转换 {converted} 行, 跳过 {skipped} 行, 共 {total_rows} 行。")
        QMessageBox.information(
            self,
            "完成",
            f"转换完成。\n\n成功: {converted} 行\n跳过: {skipped} 行 (空行 / header / 解析失败)\n输出: {out_path}",
        )
