# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
# main.py
# 主程序入口
import sys

from PySide6.QtWidgets import QApplication, QMainWindow

from signals import SignalHandler  # 导入自定义信号处理器
from ui import Ui_COORD  # 导入生成的UI类


class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.ui = Ui_COORD()
        self.ui.setupUi(self)
        # Keep the Designer work area scrollable and the primary actions visible
        # at every scale, including the 640-logical-pixel half-screen layout.
        from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget
        content = self.takeCentralWidget()
        self.ui.workspaceLayout.removeItem(self.ui.actionRow)
        self.action_footer = QWidget(self)
        self.action_footer.setObjectName("actionFooter")
        footer_layout = QHBoxLayout(self.action_footer)
        footer_layout.setContentsMargins(20, 8, 20, 8)
        footer_layout.setSpacing(12)
        for control in (self.ui.pushButton, self.ui.copyResult):
            self.ui.actionRow.removeWidget(control)
            footer_layout.addWidget(control)
        self.workspace_scroll = QScrollArea(self)
        self.workspace_scroll.setFrameShape(QFrame.NoFrame)
        self.workspace_scroll.setWidgetResizable(True)
        # A normal expanding layout keeps the Designer workspace centered while
        # leaving navigation and the fixed action footer full-width.
        from PySide6.QtWidgets import QSizePolicy
        content.setMaximumWidth(1360)
        content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        workspace_container = QWidget(self)
        workspace_container.setObjectName("workspaceContainer")
        centered = QHBoxLayout(workspace_container)
        centered.setContentsMargins(0, 0, 0, 0)
        centered.addStretch(1)
        centered.addWidget(content, 100)
        centered.addStretch(1)
        self.workspace_scroll.setWidget(workspace_container)
        root = QWidget(self)
        root_layout = QVBoxLayout(root)
        root_layout.setSpacing(0)
        root_layout.setContentsMargins(0, 0, 0, 0)
        # Navigation belongs to the viewport, not the horizontally oversized
        # coordinate content inside the scroll area.
        content.layout().removeItem(self.ui.navigationRow)
        navigation = QWidget(self)
        navigation.setLayout(self.ui.navigationRow)
        self.ui.navigationRow.setContentsMargins(20, 12, 20, 4)
        root_layout.addWidget(navigation)
        root_layout.addWidget(self.workspace_scroll, 1)
        root_layout.addWidget(self.action_footer)
        self.setCentralWidget(root)
        self.signals = SignalHandler(self.ui)
        self.ui.quit.triggered.connect(self.close)
        self.ui.copyResult.clicked.connect(self._copy_result)
        self.source_crs, self.target_crs = "EPSG:4326", "EPSG:4978"
        self.manual_operation = None  # Saved parameters never silently enable a mode.
        from PySide6.QtWidgets import QLabel
        self.manual_status = QLabel("标准 CRS / Standard CRS")
        self.manual_status.setObjectName("manualOperationStatus")
        from PySide6.QtWidgets import QSizePolicy
        self.ui.workspaceTitle.setWordWrap(False)
        self.manual_status.setWordWrap(False)
        self.manual_status.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Preferred)
        footer_layout.insertWidget(0, self.manual_status, 1)
        self.ui.sourceCrs.clicked.connect(lambda: self._choose_crs(True))
        self.ui.targetCrs.clicked.connect(lambda: self._choose_crs(False))
        self.ui.swapCrs.clicked.connect(self._swap_crs)
        self.ui.pushButton.clicked.disconnect(self.signals.perform_conversion)
        self.ui.pushButton.clicked.connect(self._convert_crs)
        self._sync_crs()
        self.signals.map_dock.hide()
        for name in ("choose_origin", "choose_target", "comboBox_3", "comboBox_4", "label", "label_2",
                     "comboBox_5", "comboBox_6", "label_4", "label_5"):
            getattr(self.ui, name).hide()
        self.setMinimumSize(480, 560)
        from PySide6.QtWidgets import QLineEdit
        for field in self.ui.stackedWidget_1.findChildren(QLineEdit):
            field.textChanged.connect(self._invalidate_result)
        self.ui.lineEdit_11.clear()
        for field in (self.ui.lineEdit_6, self.ui.lineEdit_7, self.ui.lineEdit_8):
            field.clear()
        self.ui.pushButton.setShortcut("Ctrl+Return")
        self.ui.copyResult.setShortcut("Ctrl+Shift+C")
        self.ui.mapNavigation.clicked.connect(self.signals.map_toggle_action.trigger)
        self.ui.helpNavigation.clicked.connect(self._about)
        self.signals.map_dock.visibilityChanged.connect(self.ui.mapNavigation.setChecked)
        self.menuBar().hide()
        self.ui.batchNavigation.clicked.connect(self.signals.show_batch_dialog)
        self.ui.settingsNavigation.clicked.connect(self._settings)
        self.ui.operationStatus.hide()
        self.ui.detailsToggle.toggled.connect(self.ui.operationStatus.setVisible)
        self._apply_product_language()
        from settings import load_display_preferences
        self.display_preferences = load_display_preferences()
        self._apply_theme(self.display_preferences.get("theme", 1))
        from PySide6.QtGui import QFont
        QApplication.instance().setFont(QFont("Segoe UI", 10))
        self.ui.coordinate_conversion.hide()
        self.ui.GCS_unit_1.hide()
        self.ui.GCS_unit_2.hide()
        # Hide historical menu placeholders: only expose implemented operations.
        for name in ("new_build", "open", "save", "save_as", "ellipsoid_management",
                     "ellipsoid_trans", "plane_trans", "height_fit", "ITRF_frame",
                     "calculate4", "calculate3", "calculate7", "tape_change"):
            getattr(self.ui, name).setVisible(False)
        self.ui.concern.triggered.connect(self._about)
        self.ui.help.triggered.connect(self._about)
        for name in ("lineEdit_12", "lineEdit_13", "lineEdit_14", "lineEdit_15",
                     "lineEdit_16", "lineEdit_17", "lineEdit_18", "lineEdit_19"):
            getattr(self.ui, name).setReadOnly(True)
        self.ui.lineEdit_6.setToolTip("纬度：39.9 或 39:54:00N")
        self.ui.lineEdit_7.setToolTip("经度：116.4 或 116:24:00E")
        self.statusBar().showMessage(
            "离线坐标转换 · 跨基准转换请确认适用参数" if self.signals._current_lang == "zh"
            else "Offline coordinate conversion · verify applicable datum transformations"
        )

    def _layout_navigation(self):
        from PySide6.QtWidgets import QBoxLayout
        zh = self.signals._current_lang == 'zh'
        compact = self.width() < 760
        self.ui.workspaceTitle.setText('CoordMaster')
        self.ui.workspaceTitle.setMinimumWidth(
            self.ui.workspaceTitle.fontMetrics().horizontalAdvance('CoordMaster') + 4)
        self.ui.batchNavigation.setText('批量' if zh and compact else 'Batch' if compact
                                        else '批量转换' if zh else 'Batch conversion')
        self.ui.mapNavigation.setText('地图' if zh and compact else 'Map' if compact
                                      else '地图预览' if zh else 'Map preview')
        needed = (self.ui.workspaceTitle.sizeHint().width()
                  + self.ui.navigationActions.sizeHint().width() + 64)
        self.ui.navigationRow.setDirection(
            QBoxLayout.TopToBottom if self.width() < max(760, needed)
            else QBoxLayout.LeftToRight)

    def _update_mode_badge(self):
        zh = self.signals._current_lang == 'zh'
        spec = self.manual_operation
        self.manual_status.setText(
            f"{'七参数' if zh else 'Helmert'} · {spec['direction']}"
            if spec else ('标准 CRS' if zh else 'Standard CRS'))
        self.manual_status.setMinimumWidth(
            self.manual_status.fontMetrics().horizontalAdvance(self.manual_status.text()) + 4)

    def _apply_product_language(self):
        zh = self.signals._current_lang == "zh"
        self.setWindowTitle("CoordMaster")
        for name, chinese, english in (
            ("workspaceTitle", "CoordMaster · 单点转换", "CoordMaster · Single point"),
            ("batchNavigation", "批量转换", "Batch conversion"),
            ("settingsNavigation", "设置", "Settings"),
            ("mapNavigation", "地图预览", "Map preview"),
            ("helpNavigation", "帮助", "Help"),
            ("crsSectionTitle", "坐标参考系统 (CRS)", "Coordinate reference systems (CRS)"),
            ("sourceCrsLabel", "源坐标系", "Source CRS"),
            ("targetCrsLabel", "目标坐标系", "Target CRS"),
            ("detailsToggle", "转换信息", "Operation details"),
            ("copyResult", "复制结果", "Copy results"),
            ("pushButton", "转换", "Convert"),
        ):
            getattr(self.ui, name).setText(chinese if zh else english)
        self._layout_navigation()
        self._update_mode_badge()
        self.ui.input_origin.setTitle("输入坐标" if zh else "Input coordinates")
        self.ui.output_target.setTitle("转换结果" if zh else "Conversion result")
        for name, chinese, english in (
            ("label_8", "纬度 (φ)", "Latitude (φ)"),
            ("label_9", "经度 (λ)", "Longitude (λ)"),
            ("label_10", "椭球高 (h)", "Ellipsoidal height (h)"),
            ("label_17", "纬度 (φ)", "Latitude (φ)"),
            ("label_18", "经度 (λ)", "Longitude (λ)"),
            ("label_19", "椭球高 (h)", "Ellipsoidal height (h)"),
        ):
            getattr(self.ui, name).setText(chinese if zh else english)
        self.ui.lineEdit_6.setPlaceholderText("39.912055 / 39:54:43.39N")
        self.ui.lineEdit_7.setPlaceholderText("116.404167 / 116:24:15E")
        self.ui.lineEdit_8.setPlaceholderText("50.0")
        self.statusBar().showMessage(
            "离线坐标转换 · 跨基准转换请确认适用参数" if zh
            else "Offline coordinate conversion · verify applicable datum transformations"
        )

    def _apply_theme(self, index):
        from PySide6.QtCore import Qt
        if index not in (0, 1, 2):
            index = 1
        QApplication.styleHints().setColorScheme(
            (Qt.ColorScheme.Unknown, Qt.ColorScheme.Light, Qt.ColorScheme.Dark)[index])
        self._apply_window_style()

    def _apply_window_style(self):
        from PySide6.QtCore import Qt

        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        bg = "#17191d" if dark else "#f3f6fb"
        surface = "#24272e" if dark else "#ffffff"
        input_bg = "#2d323a" if dark else "#ffffff"
        soft = "#303741" if dark else "#f3f7ff"
        text = "#eff2f8" if dark else "#172334"
        muted = "#aeb9c9" if dark else "#58677b"
        border = "#465161" if dark else "#dce4ef"
        accent = "#60a7ff" if dark else "#0866c5"
        hover = "#343e4a" if dark else "#e8eef8"
        self.setStyleSheet(f"""
            QMainWindow, QWidget#centralwidget, QWidget#workspaceContainer {{
                background: {bg}; color: {text};
            }}
            QWidget#actionFooter {{ background: {surface}; border-top: 1px solid {border}; }}
            QMenuBar, QMenu, QStatusBar {{ background: {surface}; color: {text}; }}
            QDockWidget {{ color: {text}; background: {surface}; }}
            QDockWidget::title {{ background: {soft}; color: {text};
                padding: 7px 12px; border-bottom: 1px solid {border}; }}
            QLabel#workspaceTitle {{ font-size: 22px; font-weight: 650; }}
            QLabel#crsSectionTitle {{ font-size: 13px; font-weight: 650; padding-top: 6px; }}
            QLabel#sourceCrsLabel, QLabel#targetCrsLabel {{ color: {muted}; font-size: 12px; }}
            QGroupBox#input_origin, QGroupBox#output_target,
            QGroupBox#settingsGeneral, QGroupBox#settingsProfessional {{
                background: {surface}; border: 1px solid {border};
                border-radius: 9px; margin-top: 0px; padding: 30px 12px 12px;
                font-weight: 600;
            }}
            QGroupBox#input_origin::title, QGroupBox#output_target::title,
            QGroupBox#settingsGeneral::title, QGroupBox#settingsProfessional::title {{
                subcontrol-origin: padding; subcontrol-position: top left;
                left: 13px; padding: 0 5px; background: {surface};
            }}
            QLineEdit, QComboBox {{
                background: {input_bg}; color: {text}; border: 1px solid {border};
                border-radius: 6px; min-height: 30px; padding: 3px 8px;
                selection-background-color: {accent};
            }}
            QLineEdit:focus, QComboBox:focus {{ border: 1px solid {accent}; }}
            QLineEdit:read-only {{ background: {soft}; }}
            QPushButton {{ min-height: 30px; padding: 5px 12px; }}
            QPushButton#sourceCrs, QPushButton#targetCrs {{
                text-align: left; background: {surface}; color: {text};
                border: 1px solid {border}; border-radius: 8px;
                min-height: 54px; padding: 8px 14px; font-weight: 600;
            }}
            QPushButton#sourceCrs:hover, QPushButton#targetCrs:hover {{
                border-color: {accent}; background: {hover};
            }}
            QPushButton#swapCrs {{
                color: {accent}; background: {surface}; border: 1px solid {border};
                border-radius: 7px; max-width: 46px; min-width: 46px;
                min-height: 38px; font-size: 18px; font-weight: 600;
            }}
            QPushButton#batchNavigation, QPushButton#mapNavigation,
            QPushButton#settingsNavigation, QPushButton#helpNavigation {{
                color: {text}; background: transparent;
                border: 1px solid transparent; border-radius: 6px;
                padding: 5px 12px;
            }}
            QPushButton#batchNavigation:hover, QPushButton#mapNavigation:hover,
            QPushButton#settingsNavigation:hover, QPushButton#helpNavigation:hover {{
                background: {hover};
            }}
            QPushButton#mapNavigation:checked {{ color: {accent}; background: {hover}; }}
            QPushButton#pushButton {{
                color: white; background: #0967ce; border: 1px solid #0967ce;
                border-radius: 6px; font-weight: 600; padding: 6px 20px;
            }}
            QPushButton#pushButton:hover {{ background: #187de3; }}
            QPushButton#copyResult {{
                color: {text}; background: {surface}; border: 1px solid {border};
                border-radius: 6px; padding: 6px 16px;
            }}
            QPushButton#copyResult:hover {{ background: {hover}; }}
            QPushButton#detailsToggle {{
                text-align: left; color: {muted}; background: {surface};
                border: 1px solid {border}; border-radius: 7px; min-height: 32px;
            }}
            QPushButton#detailsToggle:checked {{ color: {accent}; }}
            QLabel#operationStatus {{
                color: {muted}; background: {surface}; border: 1px solid {border};
                border-radius: 7px; padding: 12px;
            }}
        """)
        # Dialogs are separate top-level windows; style them as well as the work area.
        QApplication.instance().setStyleSheet(f"""
            QDialog {{ background: {bg}; color: {text}; }}
            QDialog QLabel, QDialog QCheckBox {{ color: {text}; }}
            QDialog QGroupBox {{
                background: {surface}; color: {text};
                border: 1px solid {border}; border-radius: 9px;
                margin-top: 0px; padding: 30px 10px 10px;
            }}
            QDialog QGroupBox::title {{
                subcontrol-origin: padding; subcontrol-position: top left;
                left: 12px; padding: 0 5px; background: {surface};
                font-weight: 600;
            }}
            QDialog QLineEdit, QDialog QComboBox, QDialog QPlainTextEdit,
            QDialog QListWidget, QDialog QTableWidget {{
                background: {input_bg}; color: {text};
                border: 1px solid {border}; border-radius: 6px;
                selection-background-color: {accent};
            }}
            QDialog QLineEdit, QDialog QComboBox {{ min-height: 30px; padding: 3px 8px; }}
            QDialog QPushButton {{
                background: {surface}; color: {text};
                border: 1px solid {border}; border-radius: 6px;
                min-height: 30px; padding: 5px 12px;
            }}
            QDialog QComboBox {{ padding-right: 28px; }}
            QDialog QComboBox::drop-down {{
                subcontrol-origin: padding; subcontrol-position: top right;
                width: 24px; border: none; background: transparent;
            }}
            QDialog QComboBox QAbstractItemView {{
                background: {surface}; color: {text}; border: 1px solid {border};
                selection-background-color: {accent}; outline: none;
            }}
            QDialog QComboBox:hover, QDialog QLineEdit:hover {{ border-color: {muted}; }}
            QDialog QComboBox:focus, QDialog QLineEdit:focus,
            QDialog QPushButton:focus {{ border: 1px solid {accent}; }}
            QDialog QDoubleSpinBox {{ background: {input_bg}; color: {text};
                min-height: 30px; }}
            QDialog QDoubleSpinBox QLineEdit {{
                background: transparent; color: {text}; border: none;
                border-radius: 0px; padding: 0px; min-height: 0px;
            }}
            QDialog QDoubleSpinBox QLineEdit:disabled {{ color: {muted}; }}
            QDialog QComboBox:disabled, QDialog QPushButton:disabled {{
                color: {muted}; background: {soft}; border-color: {border};
            }}
            QDialog QScrollArea, QDialog QWidget#batchScrollContent {{ background: {bg}; border: none; }}
            QDialog QPushButton:hover {{ background: {hover}; }}
            QDialog QPushButton#batchSourceCrs, QDialog QPushButton#batchTargetCrs {{
                min-height: 38px; text-align: left;
            }}
            QDialog QPushButton#crsDefinitionToggle {{
                color: {accent}; background: transparent;
                border: none; text-align: left;
            }}
            QDialog QLabel#crsSummary {{ color: {muted}; padding: 5px 2px; }}
        """)

    def _settings(self):
        from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QGroupBox, QLabel, QPushButton, QVBoxLayout

        from i18n import apply_language, save_pref
        zh = self.signals._current_lang == "zh"
        dialog = QDialog(self)
        dialog.setWindowTitle("设置" if zh else "Settings")
        dialog.setMinimumWidth(440)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)
        header = QLabel("偏好设置" if zh else "Preferences")
        header.setStyleSheet("font-size: 18px; font-weight: 600;")
        layout.addWidget(header)
        general = QGroupBox("常规" if zh else "General")
        general.setObjectName("settingsGeneral")
        form = QFormLayout(general)
        form.setContentsMargins(12, 8, 12, 12)
        form.setSpacing(10)
        language = QComboBox()
        language.addItems(["中文", "English"])
        language.setCurrentIndex(0 if zh else 1)
        theme = QComboBox()
        theme.addItems(["系统", "浅色", "深色"] if zh else ["System", "Light", "Dark"])
        theme.setCurrentIndex(self.display_preferences.get("theme", 1))
        form.addRow("语言" if zh else "Language", language)
        form.addRow("外观" if zh else "Appearance", theme)
        layout.addWidget(general)
        professional = QGroupBox("专业工具" if zh else "Professional tools")
        professional.setObjectName("settingsProfessional")
        pro_layout = QVBoxLayout(professional)
        pro_layout.setContentsMargins(18, 22, 18, 14)
        pro_layout.setSpacing(8)
        layout.addWidget(professional)

        def change_language(index):
            self.signals._current_lang = "zh" if index == 0 else "en"
            save_pref(self.signals._current_lang)
            apply_language(self.ui, self.signals._current_lang)
            self._apply_product_language()
            chinese = index == 0
            dialog.setWindowTitle("设置" if chinese else "Settings")
            header.setText("偏好设置" if chinese else "Preferences")
            general.setTitle("常规" if chinese else "General")
            professional.setTitle("专业工具" if chinese else "Professional tools")
            form.labelForField(language).setText("语言" if chinese else "Language")
            form.labelForField(theme).setText("外观" if chinese else "Appearance")
            for item, title in enumerate(["系统", "浅色", "深色"] if chinese else ["System", "Light", "Dark"]):
                theme.setItemText(item, title)
            parameters.setText("基准转换参数…" if chinese else "Datum transformation parameters…")
            projection.setText("投影参数…" if chinese else "Projection parameters…")
            close.setText("关闭" if chinese else "Close")
            self.signals._refresh_map_dock()
        language.currentIndexChanged.connect(change_language)
        def change_theme(index):
            from settings import save_display_preferences
            self._apply_theme(index)
            self.display_preferences["theme"] = index
            try:
                save_display_preferences(self.display_preferences)
            except OSError as exc:
                self.statusBar().showMessage(str(exc))
        theme.currentIndexChanged.connect(change_theme)
        projection = QPushButton("投影参数…" if zh else "Projection parameters…")
        projection.clicked.connect(self.signals.show_projection_dialog)
        pro_layout.addWidget(projection)
        parameters = QPushButton("基准转换参数…" if zh else "Datum transformation parameters…")
        parameters.clicked.connect(self.signals.show_datum_dialog)
        pro_layout.addWidget(parameters)
        close = QPushButton("关闭" if zh else "Close")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    def resizeEvent(self, event):
        self._layout_navigation()
        from PySide6.QtWidgets import QBoxLayout
        self.ui.coordinateColumns.setDirection(
            QBoxLayout.TopToBottom if event.size().width() < 720 else QBoxLayout.LeftToRight
        )
        self.ui.crsSelection.setDirection(
            QBoxLayout.TopToBottom if event.size().width() < 550 else QBoxLayout.LeftToRight
        )
        super().resizeEvent(event)

    def _invalidate_result(self):
        self.ui.copyResult.setEnabled(False)
        self.statusBar().showMessage("输入已更改，请转换" if self.signals._current_lang == "zh" else "Input changed — convert to update results")
        for name in ("lineEdit_12", "lineEdit_13", "lineEdit_14", "lineEdit_15",
                     "lineEdit_16", "lineEdit_17", "lineEdit_18", "lineEdit_19", "projectedHeight"):
            getattr(self.ui, name).clear()
        self.ui.operationStatus.setText("结果已失效，请重新转换" if self.signals._current_lang == "zh" else "Result out of date — convert again")
        self.signals.last_input_geodetic = self.signals.last_output_geodetic = None
        self.signals._refresh_map_dock()

    def _choose_crs(self, source):
        from crs_dialog import CrsDialog
        dialog = CrsDialog(self.source_crs if source else self.target_crs, self.signals._current_lang, self)
        if dialog.exec():
            if source:
                self.source_crs = dialog.selected_crs
            else:
                self.target_crs = dialog.selected_crs
            self._sync_crs()

    def _sync_crs(self):
        from pyproj import CRS
        for definition, button, stack in (
            (self.source_crs, self.ui.sourceCrs, self.ui.stackedWidget_1),
            (self.target_crs, self.ui.targetCrs, self.ui.stackedWidget_2),
        ):
            crs = CRS.from_user_input(definition)
            from PySide6.QtCore import Qt
            from PySide6.QtWidgets import QSizePolicy
            button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            button.setText(f"{button.fontMetrics().elidedText(crs.name, Qt.ElideRight, max(160, self.width() // 2 - 100))}\n{':'.join(crs.to_authority() or ('Custom',))}")
            button.setToolTip(f"{crs.name}\n{crs.type_name}")
            stack.setCurrentIndex(0 if crs.is_geocentric else 1 if crs.is_geographic else 2)
        source, target = CRS(self.source_crs), CRS(self.target_crs)
        for crs, labels in ((source, ("label_11", "label_12")), (target, ("label_20", "label_21"))):
            if crs.is_projected:
                units = crs.axis_info[0].unit_name
                getattr(self.ui, labels[0]).setText(f"E / X ({units})")
                getattr(self.ui, labels[1]).setText(f"N / Y ({units})")
        self._invalidate_result()

    def _swap_crs(self):
        # Preserve the current input; swapping never replaces it with rounded output.
        self.source_crs, self.target_crs = self.target_crs, self.source_crs
        self._sync_crs()

    def _convert_crs(self):
        from pyproj import CRS
        source = CRS.from_user_input(self.source_crs)
        target = CRS.from_user_input(self.target_crs)
        fields = {
            0: (self.ui.lineEdit, self.ui.lineEdit_4, self.ui.lineEdit_5),
            1: (self.ui.lineEdit_7, self.ui.lineEdit_6, self.ui.lineEdit_8),
            2: (self.ui.lineEdit_9, self.ui.lineEdit_10, self.ui.lineEdit_11),
        }[self.ui.stackedWidget_1.currentIndex()]
        try:
            if source.is_geographic:
                x = self.signals.converter.parse_angle(fields[0].text(), "lon")
                y = self.signals.converter.parse_angle(fields[1].text(), "lat")
            else:
                x, y = (float(field.text()) for field in fields[:2])
            z = float(fields[2].text()) if fields[2].text().strip() else None
            result = self.signals.converter.convert_crs(x, y, z, source, target, manual=self.manual_operation)
            operation = dict(self.signals.converter.last_operation)
            if target.is_geocentric:
                self.signals.display_ecef(*result)
            elif target.is_geographic:
                self.ui.lineEdit_15.setText(f"{result[1]:.9f}")
                self.ui.lineEdit_16.setText(f"{result[0]:.9f}")
                self.ui.lineEdit_17.setText(f"{result[2]:.4f}" if len(result) == 3 else "")
            else:
                self.ui.lineEdit_18.setText(f"{result[0]:.4f}")
                self.ui.lineEdit_19.setText(f"{result[1]:.4f}")
                self.ui.projectedHeight.setText(f"{result[2]:.4f}" if len(result) == 3 else "")
            for definition, values, attr in ((source, (x, y, z), "last_input_geodetic"),
                                               (target, (*result[:2], result[2] if len(result) == 3 else None), "last_output_geodetic")):
                try:
                    point = self.signals.converter.convert_crs(*values, definition, "EPSG:4326")
                    setattr(self.signals, attr, point[:2])
                except ValueError:
                    # A preview failure must not discard a valid conversion.
                    setattr(self.signals, attr, None)
            self.signals._refresh_map_dock()
            self.ui.copyResult.setEnabled(True)
            self.statusBar().showMessage("转换成功" if self.signals._current_lang == "zh" else "Conversion complete")
            zh = self.signals._current_lang == "zh"
            accuracy = operation["accuracy_metres"]
            accuracy_text = f"{accuracy:g} m" if accuracy is not None else ("未知" if zh else "unknown")
            ballpark = operation["ballpark"]
            ballpark_text = ("是" if zh else "yes") if ballpark else (
                ("否" if zh else "no") if ballpark is False else ("未报告" if zh else "not reported"))
            self.ui.operationStatus.setText(
                f"{operation['description']}\n"
                f"{'标称精度' if zh else 'Reported accuracy'}: {accuracy_text} · Ballpark: {ballpark_text}\n"
                f"{operation['area'] or ('适用区域未报告' if zh else 'Area not reported')}\n"
                + ("附加高度不代表垂直基准转换；标称精度不是成果认证。" if zh else
                   "Extra height is not a vertical datum transformation; reported accuracy is not certification.")
            )
        except ValueError as exc:
            self._invalidate_result()
            self.ui.operationStatus.setText(str(exc))
            self.ui.detailsToggle.setChecked(True)
            self.statusBar().showMessage("转换失败，请检查输入与 CRS" if self.signals._current_lang == "zh" else "Conversion failed — check input and CRS")

    def _copy_result(self):
        page = self.ui.stackedWidget_2.currentWidget()
        from PySide6.QtWidgets import QLineEdit
        values = [field.text() for field in page.findChildren(QLineEdit)]
        if any(values):
            QApplication.clipboard().setText("\t".join(values))
            self.statusBar().showMessage("结果已复制" if self.signals._current_lang == "zh" else "Results copied", 4000)

    def _about(self):
        from PySide6.QtWidgets import QMessageBox
        zh = self.signals._current_lang == "zh"
        body = (
            "CoordMaster — 离线坐标转换\n"
            "支持地理坐标、ECEF、投影坐标与批量 CSV。\n"
            "经纬度可输入十进制度或 DMS。\n"
            "跨基准转换请核对适用区域和转换参数。"
            if zh else
            "CoordMaster — Offline coordinate conversion\n"
            "Supports geographic, ECEF, projected coordinates and batch CSV.\n"
            "Enter decimal degrees or DMS.\n"
            "Verify the area and parameters for datum transformations."
        )
        QMessageBox.about(self, "CoordMaster", body)


def main():
    app = QApplication(sys.argv)
    from PySide6.QtWidgets import QStyleFactory
    if "windows11" in QStyleFactory.keys():
        app.setStyle("windows11")
    app.setApplicationName("CoordMaster")
    app.setOrganizationName("CoordMaster")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
