# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Offline batch CSV conversion with preview, column mapping and atomic output."""

import csv
import math
import os

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from csv_io import atomic_csv_output, ensure_distinct_paths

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


def result_columns(kind, originals=()):
    axes = {'geodetic': ('lon', 'lat', 'h'), 'plane': ('E', 'N', 'h'), 'ecef': ('X', 'Y', 'Z')}[kind]
    used = {name.casefold() for name in originals}
    names = []
    for base in [*(f'result_{axis}' for axis in axes), 'conversion_status', 'conversion_error']:
        name, suffix = base, 2
        while name.casefold() in used:
            name = f'{base}_{suffix}'
            suffix += 1
        used.add(name.casefold())
        names.append(name)
    return names


class CsvWorker(QThread):
    range_changed = Signal(int)
    progress_changed = Signal(int)
    completed = Signal(int, int, int, str)
    failed = Signal(str)

    def __init__(self, converter, arguments, parent=None, crs_mode=False, columns=None, has_header=False, manual=None, append=False):
        super().__init__(parent)
        self.converter = converter
        self.arguments = arguments
        self.crs_mode = crs_mode
        self.columns = columns
        self.has_header = has_header
        self.manual = dict(manual) if manual is not None else None
        self.append = append
        self.stats = {'success': 0, 'failed': 0, 'blank': 0, 'header': 0}

    def run(self):
        converter = self.converter
        in_path, out_path, src_kind, tgt_kind, src_crs, tgt_crs = self.arguments
        # 先数行数用于进度条 (可能很大但 CSV 控制点表通常 ≤ 几万行, 不会再扫一遍是可接受的)。
        try:
            with open(in_path, newline="", encoding="utf-8-sig") as fh:
                total_rows = 0
                width = None
                for record in csv.reader(fh, strict=True):
                    if self.append and record:
                        if width is None:
                            width = len(record)
                        elif len(record) != width:
                            raise ValueError(f'CSV record {total_rows + 1}: inconsistent column count / 列数不一致')
                    if self.isInterruptionRequested():
                        raise InterruptedError("已取消，原输出文件未修改")
                    total_rows += 1
        except (OSError, UnicodeError, InterruptedError, ValueError, csv.Error) as exc:
            self.failed.emit(f"无法读输入文件: {exc}")
            return

        self.range_changed.emit(max(total_rows, 1))
        converted = 0
        skipped = 0

        try:
            with (
                open(in_path, newline="", encoding="utf-8-sig") as fin,
                atomic_csv_output(in_path, out_path) as fout,
            ):
                reader = csv.reader(fin, strict=True)
                writer = csv.writer(fout)
                for i, row in enumerate(reader):
                    if self.isInterruptionRequested():
                        raise InterruptedError("已取消，原输出文件未修改")
                    if i % 256 == 0:
                        self.progress_changed.emit(i + 1)
                    if self.append and row and len(row) != width:
                        raise ValueError(f'CSV record {i + 1}: inconsistent column count / 列数不一致')
                    original = list(row)
                    if i == 0 and self.has_header:
                        self.stats['header'] += 1
                        if self.append:
                            writer.writerow(original + result_columns(tgt_kind, original))
                        continue
                    if not row or all(not c.strip() for c in row):
                        self.stats['blank'] += 1
                        skipped += 1
                        if self.append:
                            writer.writerow((original or [''] * (width or 0)) + ['', '', '', 'blank', ''])
                        continue
                    if self.columns is not None:
                        if i == 0 and self.has_header:
                            continue
                        try:
                            row = [row[index] if index is not None else "" for index in self.columns]
                        except IndexError:
                            self.stats['failed'] += 1
                            skipped += 1
                            if self.append:
                                writer.writerow(original + ['', '', '', 'error', 'missing_coordinate_column'])
                            continue
                    # 首行 header 识别 (x/y/z 大小写不敏感, 允许常见别名 lat/lon/h, X/Y/Z)
                    if i == 0 and not self.append:
                        cells = [c.strip().lower() for c in row]
                        if all(
                            c in {"x", "y", "z", "lat", "lon", "h", "latitude", "longitude", "height"} for c in cells
                        ):
                            self.stats['header'] += 1
                            skipped += 1
                            continue
                    if len(row) < (2 if self.crs_mode else 3):
                        self.stats['failed'] += 1
                        skipped += 1
                        if self.append:
                            writer.writerow(original + ['', '', '', 'error', 'missing_coordinate_column'])
                        continue
                    try:
                        x = float(row[0])
                        y = float(row[1])
                        z = float(row[2]) if len(row) > 2 and row[2].strip() else None
                        if not all(math.isfinite(value) for value in (x, y, z) if value is not None):
                            raise ValueError('Non-finite coordinate')
                        if z is None and not self.crs_mode:
                            raise ValueError("Missing third coordinate")
                    except ValueError:
                        self.stats['failed'] += 1
                        skipped += 1
                        if self.append:
                            writer.writerow(original + ['', '', '', 'error', 'invalid_numeric_coordinate'])
                        continue
                    try:
                        if self.crs_mode:
                            first, second = (y, x) if src_kind == "geodetic" else (x, y)
                            result = converter.convert_crs(first, second, z, src_crs, tgt_crs, manual=self.manual)
                            if tgt_kind == "geodetic" and not self.append:
                                result = (result[1], result[0], *result[2:])
                        else:
                            result = converter.convert_point(x, y, z, src_kind, tgt_kind, src_crs, tgt_crs)
                            if self.append and tgt_kind == 'geodetic':
                                result = (result[1], result[0], *result[2:])
                    except ValueError as exc:
                        self.stats['failed'] += 1
                        if self.append:
                            writer.writerow(original + ['', '', '', 'error', str(exc)[:240]])
                        skipped += 1
                        # 单点失败不终止整批 (e.g. 某行超带号范围); 状态条会汇总。
                        continue
                    values = [f"{v:.6f}" for v in result]
                    if self.crs_mode and len(values) == 2:
                        values.append("")
                    writer.writerow(original + values + ['ok', ''] if self.append else values)
                    converted += 1
                    self.stats['success'] += 1
                if self.isInterruptionRequested():
                    raise InterruptedError('Cancelled / 已取消，原输出文件未修改')
        except Exception as exc:
            self.failed.emit(str(exc))
            return

        self.completed.emit(converted, skipped, total_rows, out_path)


class BatchDialog(QDialog):
    """批量 CSV 坐标转换对话框。

    持有主窗口 signal_handler 引用以复用其 converter / get_crs_for_kind /
    projection_params —— 唯一真源, 不在 BatchDialog 里复制 ellipsoid_to_proj 字典。
    """

    def __init__(self, signal_handler, parent=None):
        super().__init__(parent)
        self.signal_handler = signal_handler
        operation = getattr(parent, "manual_operation", None)
        self.manual_operation = dict(operation) if operation is not None else None
        self.setWindowTitle("批量 CSV 坐标转换")
        self.setMinimumWidth(600)
        self.resize(780, 800)
        self._build_ui()
        self.crs_mode = parent is not None and hasattr(parent, "source_crs")
        if self.crs_mode:
            self.legacy_parameters.hide()
            self.source_crs, self.target_crs = parent.source_crs, parent.target_crs
            self._sync_crs()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def text(self, zh, en):
        return zh if self.signal_handler._current_lang == "zh" else en

    def _build_ui(self):
        self.setWindowTitle(self.text("批量 CSV 坐标转换", "Batch CSV conversion"))
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 12, 16, 12)
        outer.setSpacing(10)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        content.setObjectName('batchScrollContent')
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(10)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)
        layout.addWidget(QLabel("手动 Helmert / Manual · " + self.manual_operation['direction'] +
                                " · " + self.manual_operation['convention'] + " · 精度未知 / unknown accuracy"
                                if self.manual_operation else "标准 CRS / Standard CRS"))

        # ---- 参数区 (Form) ----
        self.legacy_parameters = QWidget(self)
        form = QFormLayout(self.legacy_parameters)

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
        layout.addWidget(self.legacy_parameters)

        crs_group = QGroupBox(self.text("坐标参考系统 (CRS)", "Coordinate reference systems (CRS)"), self)
        crs_group.setObjectName("batchCrsGroup")
        crs_row = QHBoxLayout(crs_group)
        self.source_crs_button = QPushButton(self.text("选择源 CRS…", "Select source CRS…"))
        self.target_crs_button = QPushButton(self.text("选择目标 CRS…", "Select target CRS…"))
        self.source_crs_button.setObjectName("batchSourceCrs")
        self.target_crs_button.setObjectName("batchTargetCrs")
        self.source_crs_button.clicked.connect(lambda: self._choose_crs(True))
        self.target_crs_button.clicked.connect(lambda: self._choose_crs(False))
        for name, button in ((self.text("源坐标系", "Source CRS"), self.source_crs_button),
                             (self.text("目标坐标系", "Target CRS"), self.target_crs_button)):
            column = QVBoxLayout()
            column.addWidget(QLabel(name))
            column.addWidget(button)
            crs_row.addLayout(column, 1)
        layout.addWidget(crs_group)

        # ---- 文件区 ----
        file_row1 = QHBoxLayout()
        self.input_path_edit = QLineEdit(self)
        self.input_path_edit.setPlaceholderText(self.text("输入 CSV：预览后选择坐标列", "Input CSV: preview and map coordinate columns"))
        self.pick_input_button = btn_pick_input = QPushButton(self.text("导入 CSV…", "Import CSV…"), self)
        btn_pick_input.clicked.connect(self._pick_input)
        file_row1.addWidget(QLabel(self.text("输入 CSV:", "Input CSV:")))
        file_row1.addWidget(self.input_path_edit, 1)
        file_row1.addWidget(btn_pick_input)
        layout.addLayout(file_row1)

        file_row2 = QHBoxLayout()
        self.output_path_edit = QLineEdit(self)
        self.output_path_edit.setPlaceholderText(self.text("输出 CSV 路径（成功后替换已有文件）", "Output CSV (existing file replaced only on success)"))
        self.pick_output_button = btn_pick_output = QPushButton(self.text("导出位置…", "Export location…"), self)
        btn_pick_output.clicked.connect(self._pick_output)
        file_row2.addWidget(QLabel(self.text("输出 CSV:", "Output CSV:")))
        file_row2.addWidget(self.output_path_edit, 1)
        file_row2.addWidget(btn_pick_output)
        layout.addLayout(file_row2)

        preview_group = QGroupBox(self.text("原始 CSV 预览（前 8 行，含首行）", "Raw CSV preview (first 8 rows, including first row)"), self)
        preview_group.setObjectName("batchPreviewGroup")
        preview_layout = QVBoxLayout(preview_group)
        self.preview = QTableWidget(0, 0, self)
        from PySide6.QtWidgets import QHeaderView
        self.preview.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.preview.horizontalHeader().setStretchLastSection(True)
        self.preview.horizontalHeader().setDefaultSectionSize(150)
        self.preview.setAlternatingRowColors(True)
        self.preview.setMinimumHeight(170)
        self.preview.setEditTriggers(QTableWidget.NoEditTriggers)
        preview_layout.addWidget(self.preview)

        mapping_group = QGroupBox(self.text("坐标列映射", "Coordinate column mapping"), self)
        mapping_group.setObjectName("batchMappingGroup")
        mapping_layout = QVBoxLayout(mapping_group)
        self.header_check = QCheckBox(self.text("首行为表头", "First row contains column names"), self)
        mapping_layout.addWidget(self.header_check)
        mapping = QHBoxLayout()
        mapping.setSpacing(12)
        self.column_combos = []
        self.column_labels = []
        for label in ("纬度", "经度", "高度（可选）"):
            column = QVBoxLayout()
            field_label = QLabel(label)
            self.column_labels.append(field_label)
            column.addWidget(field_label)
            combo = QComboBox(self)
            combo.setMinimumWidth(100)
            self.column_combos.append(combo)
            column.addWidget(combo)
            mapping.addLayout(column, 1)
        mapping_layout.addLayout(mapping)
        layout.addWidget(mapping_group)
        layout.addWidget(preview_group, 1)
        self.input_path_edit.textChanged.connect(self._preview_input)
        self.input_path_edit.textChanged.connect(self.input_path_edit.setToolTip)
        self.output_path_edit.textChanged.connect(self.output_path_edit.setToolTip)
        btn_pick_input.setMinimumWidth(130)
        btn_pick_output.setMinimumWidth(130)
        self._preview_path = None

        self.output_mode = QComboBox(self)
        self.output_mode.setObjectName('batchOutputMode')
        self.output_mode.addItem(self.text('保留原始列并追加结果（默认）', 'Preserve original columns and append results (default)'), True)
        self.output_mode.addItem(self.text('仅输出转换坐标（兼容旧版）', 'Coordinates only (legacy compatibility)'), False)
        layout.addWidget(self.output_mode)
        self.schema_label = QLabel(self)
        self.schema_label.setWordWrap(True)
        layout.addWidget(self.schema_label)
        self.output_mode.currentIndexChanged.connect(self._update_schema)
        self.header_check.toggled.connect(self._update_schema)
        self.tgt_kind_combo.currentIndexChanged.connect(self._update_schema)
        self._update_schema()

        # ---- 进度 + 状态 ----
        self.progress = QProgressBar(self)
        self.progress.setRange(0, 1)
        outer.addWidget(self.progress)

        self.status_label = QLabel(self.text("待执行", "Ready"), self)
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setWordWrap(True)
        outer.addWidget(self.status_label)

        # ---- 执行 / 关闭 ----
        btn_row = QHBoxLayout()
        self.convert_btn = QPushButton(self.text("开始转换", "Convert"), self)
        self.convert_btn.clicked.connect(self._run)
        self.cancel_btn = QPushButton(self.text("取消任务", "Cancel task"), self)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel)
        btn_row.addWidget(self.cancel_btn)
        btn_close = QPushButton(self.text("关闭", "Close"), self)
        btn_close.clicked.connect(self.reject)
        btn_row.addStretch(1)
        btn_row.addWidget(self.convert_btn)
        btn_row.addWidget(btn_close)
        outer.addLayout(btn_row)

    # ------------------------------------------------------------------
    # 文件选择
    # ------------------------------------------------------------------
    def _choose_crs(self, source):
        from crs_dialog import CrsDialog
        current = getattr(self, "source_crs" if source else "target_crs", "EPSG:4326")
        dialog = CrsDialog(current, self.signal_handler._current_lang, self)
        if dialog.exec():
            setattr(self, "source_crs" if source else "target_crs", dialog.selected_crs)
            if not hasattr(self, "source_crs"):
                self.source_crs = "EPSG:4326"
            if not hasattr(self, "target_crs"):
                self.target_crs = "EPSG:4326"
            self.crs_mode = True
            self._sync_crs()

    def _sync_crs(self):
        self.legacy_parameters.hide()
        from pyproj import CRS
        for definition, button, combo in (
            (self.source_crs, self.source_crs_button, self.src_kind_combo),
            (self.target_crs, self.target_crs_button, self.tgt_kind_combo),
        ):
            crs = CRS(definition)
            authority = crs.to_authority()
            identifier = ":".join(authority) if authority else self.text("自定义 CRS", "Custom CRS")
            button.setText(f"{crs.name}\n{identifier}")
            button.setToolTip(f"{crs.name}\n{crs.type_name}")
            combo.setCurrentIndex(0 if crs.is_geocentric else 1 if crs.is_geographic else 2)
            combo.setEnabled(False)
        for combo in (self.src_ellipsoid_combo, self.tgt_ellipsoid_combo,
                      self.src_projection_combo, self.tgt_projection_combo):
            combo.setEnabled(False)
        zh = self.signal_handler._current_lang == "zh"
        geographic = CRS(self.source_crs).is_geographic
        required_height = (self.manual_operation is not None or
                           any(len(CRS(crs).axis_info) == 3 for crs in (self.source_crs, self.target_crs)))
        labels = (("纬度", "经度", "高度（可选）") if zh else ("Latitude", "Longitude", "Height (optional)")) if geographic else ("X / E", "Y / N", "Z / h")
        for label, text in zip(self.column_labels, labels):
            label.setText(text)
        if required_height:
            self.column_labels[2].setText(self.text('椭球高 / Z（必需）', 'Ellipsoidal height / Z (required)'))
        self._update_schema()
        self.input_path_edit.setPlaceholderText("选择 CSV 后在下方映射坐标列；未知高度不补零" if zh else "Select CSV, then map coordinate columns below; missing height is not zero")

    def _preview_input(self):
        from itertools import islice
        path = self.input_path_edit.text().strip()
        self._preview_path = None
        self.preview.setRowCount(0)
        try:
            with open(path, newline="", encoding="utf-8-sig") as stream:
                rows = list(islice(csv.reader(stream), 8))
        except (OSError, UnicodeError, csv.Error):
            return
        if not rows:
            return
        count = max(map(len, rows))
        self.preview.setColumnCount(count)
        self.preview.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, text in enumerate(row):
                self.preview.setItem(row_index, column, QTableWidgetItem(text))
        names = [cell.strip().lower() for cell in rows[0]]
        aliases = ({"lat", "latitude", "x", "easting"},
                   {"lon", "longitude", "y", "northing"}, {"h", "height", "z", "altitude"})
        header = any(name in set.union(*aliases) for name in names)
        self.header_check.setChecked(header)
        for position, combo in enumerate(self.column_combos):
            combo.clear()
            if position == 2:
                combo.addItem(self.text("无高度", "No height"), None)
            for index in range(count):
                label = rows[0][index] if header and index < len(rows[0]) else str(index + 1)
                combo.addItem(f"{index + 1}: {label}", index)
            matched = next((index for index, name in enumerate(names) if header and name in aliases[position]),
                           position if position < count else None)
            combo.setCurrentIndex(combo.findData(matched))
        self._preview_path = path
        self._update_schema()

    def _update_schema(self):
        if not hasattr(self, 'schema_label'):
            return
        originals = []
        if self.header_check.isChecked() and self.preview.rowCount():
            originals = [self.preview.item(0, col).text() if self.preview.item(0, col) else ''
                         for col in range(self.preview.columnCount())]
        names = result_columns(self.tgt_kind_combo.currentData(), originals)
        self.schema_label.setToolTip(self.text(
            '无表头输入不添加表头；h 为椭球高/可选附加高度，非垂直基准转换；Z 为空间直角坐标。',
            'Headerless input stays headerless; h is optional/ellipsoidal height, not a vertical datum conversion; Z is Cartesian.'))
        self.schema_label.setText(
            (', '.join(names) if self.output_mode.currentData() else self.text('旧版：lat/lon/h 或 X/Y/Z；无表头', 'Legacy: lat/lon/h or X/Y/Z; no header'))
        )

    def _pick_input(self):
        path, _ = QFileDialog.getOpenFileName(self, self.text("选择输入 CSV", "Select input CSV"), "", "CSV Files (*.csv);;All Files (*)")
        if path:
            self.input_path_edit.setText(path)

    def _pick_output(self):
        path, _ = QFileDialog.getSaveFileName(self, self.text("选择输出 CSV", "Select output CSV"), "", "CSV Files (*.csv);;All Files (*)")
        if path:
            self.output_path_edit.setText(path)

    # ------------------------------------------------------------------
    # 执行
    # ------------------------------------------------------------------
    def _run(self):
        in_path = self.input_path_edit.text().strip()
        out_path = self.output_path_edit.text().strip()
        if not in_path or not os.path.isfile(in_path):
            QMessageBox.warning(self, self.text("输入", "Input"), self.text("请选择有效的输入 CSV 文件。", "Select a valid input CSV file."))
            return
        if not out_path:
            QMessageBox.warning(self, self.text("输出", "Output"), self.text("请指定输出 CSV 路径。", "Choose an output CSV path."))
            return
        try:
            ensure_distinct_paths(in_path, out_path)
        except (OSError, ValueError) as exc:
            self.status_label.setText(self.text(
                '输入与输出不能是同一个文件。', 'Input and output must be different files.'))
            self.output_path_edit.setFocus()
            self.output_path_edit.setToolTip(str(exc))
            return
        if os.path.isfile(out_path):
            answer = QMessageBox.question(
                self, self.text('确认替换', 'Confirm replacement'),
                self.text('输出文件已存在。转换成功后替换它？',
                          'The output file exists. Replace it only after a successful conversion?'),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        src_kind = self.src_kind_combo.currentData()
        tgt_kind = self.tgt_kind_combo.currentData()
        src_ell = self.src_ellipsoid_combo.currentText()
        tgt_ell = self.tgt_ellipsoid_combo.currentText()
        src_proj = self.src_projection_combo.currentText()
        tgt_proj = self.tgt_projection_combo.currentText()

        # CRS 字符串与 projection_params 复用主窗口真源 —— 注意 params 用短名 key
        # (与 perform_conversion 一致)。BatchDialog 不自己持有 projection_params，用户在
        # ProjectionDialog 里设的 zone/CM/hemisphere/Custom CRS 字符串会透传到此处。
        params = self.signal_handler.projection_params
        try:
            if self.crs_mode:
                src_crs, tgt_crs = self.source_crs, self.target_crs
            else:
                src_crs = self.signal_handler.get_crs_for_kind(src_ell, src_kind, src_proj, params.get(src_proj, {}))
                tgt_crs = self.signal_handler.get_crs_for_kind(tgt_ell, tgt_kind, tgt_proj, params.get(tgt_proj, {}))
        except Exception as exc:
            QMessageBox.critical(
                self,
                self.text("CRS 错误", "CRS error"),
                self.text(f"无法构造 CRS: {exc}", f"Could not create CRS: {exc}"),
            )
            return

        columns = None
        if self.crs_mode and self._preview_path == in_path:
            columns = tuple(combo.currentData() for combo in self.column_combos)
            if columns[0] is None or columns[1] is None or len({c for c in columns if c is not None}) != sum(c is not None for c in columns):
                QMessageBox.warning(self, self.text("字段映射", "Column mapping"), self.text("请选择不同的坐标列。", "Choose distinct coordinate columns."))
                return
        self.worker = CsvWorker(
            self.signal_handler.converter,
            (in_path, out_path, src_kind, tgt_kind, src_crs, tgt_crs), self, crs_mode=self.crs_mode,
            columns=columns, has_header=self.header_check.isChecked(), manual=self.manual_operation,
            append=self.output_mode.currentData(),
        )
        self.convert_btn.setEnabled(False)
        self._set_inputs_enabled(False)
        self.cancel_btn.setEnabled(True)
        self.status_label.setText(self.text("正在转换…关闭窗口可取消", "Converting… close to request cancellation"))
        self.worker.range_changed.connect(lambda maximum: self.progress.setRange(0, maximum))
        self.worker.progress_changed.connect(self.progress.setValue)
        self.worker.completed.connect(self._completed)
        self.worker.failed.connect(lambda message: self.status_label.setText(message))
        self.worker.finished.connect(lambda: self.convert_btn.setEnabled(True))
        self.worker.finished.connect(lambda: self._set_inputs_enabled(True))
        self.worker.finished.connect(lambda: self.cancel_btn.setEnabled(False))
        self.worker.start()

    def _set_inputs_enabled(self, enabled):
        for widget in (self.input_path_edit, self.output_path_edit, self.source_crs_button,
                       self.target_crs_button, self.header_check, self.pick_input_button,
                       self.pick_output_button, self.output_mode, *self.column_combos):
            widget.setEnabled(enabled)

    def _cancel(self):
        if hasattr(self, "worker") and self.worker.isRunning():
            self.worker.requestInterruption()
            self.cancel_btn.setEnabled(False)
            self.status_label.setText(self.text("正在取消…原输出文件将保留", "Cancelling… original output will be preserved"))

    def reject(self):
        if hasattr(self, "worker") and self.worker.isRunning():
            self.worker.requestInterruption()
            self.status_label.setText(self.text("正在取消…", "Cancelling…"))
            return
        super().reject()

    def closeEvent(self, event):
        if hasattr(self, "worker") and self.worker.isRunning():
            self.reject()
            event.ignore()
        else:
            event.accept()

    def _completed(self, converted, skipped, total_rows, out_path):
        self.progress.setValue(total_rows)
        stats = self.worker.stats
        summary = self.text(
            f"成功 {converted} · 失败 {stats['failed']} · 空行 {stats['blank']} · 表头 {stats['header']}",
            f"Success {converted} · Failed {stats['failed']} · Blank {stats['blank']} · Header {stats['header']}")
        summary += self.text('（坏行保留）', ' (invalid rows retained)') if self.worker.append else self.text('（坏行跳过）', ' (invalid rows skipped)')
        self.status_label.setText(f'{summary}\n{out_path}')
        self.status_label.setToolTip(out_path)
