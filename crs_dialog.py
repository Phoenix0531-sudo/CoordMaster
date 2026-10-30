# SPDX-License-Identifier: MIT
"""Small offline CRS picker backed by the installed PROJ database."""
import json

from pyproj import CRS, database
from pyproj.exceptions import CRSError
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from settings import config_path


class CrsDialog(QDialog):
    COMMON = ("EPSG:4326", "EPSG:4490", "EPSG:4979", "EPSG:4978", "EPSG:32650", "EPSG:3857")

    def __init__(self, current="EPSG:4326", language="zh", parent=None):
        super().__init__(parent)
        self.zh = language == "zh"
        self.selected_crs = current
        self._catalog = None
        self.setWindowTitle(self.tr_text("选择坐标参考系", "Choose coordinate reference system"))
        self.resize(700, 520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.tr_text("搜索 EPSG 编号、名称，或输入完整 CRS 定义", "Search EPSG code, name, or enter a full CRS definition"))
        layout.addWidget(self.search)
        self.splitter = QSplitter(Qt.Horizontal)
        self.results = QTreeWidget()
        self.results.setColumnCount(3)
        self.results.setHeaderLabels([self.tr_text('代码', 'Code'), self.tr_text('名称', 'Name'), self.tr_text('类型', 'Type')])
        self.results.setMinimumHeight(180)
        self.results.setSortingEnabled(True)
        header = self.results.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.results.setRootIsDecorated(False)
        self.splitter.addWidget(self.results)
        details = QWidget()
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(8, 0, 0, 0)
        self.splitter.addWidget(details)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        layout.addWidget(self.splitter, 1)
        self.crs_summary = QLabel()
        self.crs_summary.setWordWrap(True)
        self.crs_summary.setObjectName("crsSummary")
        details_layout.addWidget(self.crs_summary)
        self.definition_toggle = QPushButton(self.tr_text("查看完整 CRS 定义", "Show full CRS definition"))
        self.definition_toggle.setCheckable(True)
        self.definition_toggle.setObjectName("crsDefinitionToggle")
        details_layout.addWidget(self.definition_toggle)
        self.definition = QPlainTextEdit()
        self.definition.setReadOnly(True)
        self.definition.setMaximumHeight(135)
        self.definition.setVisible(False)
        self.definition_toggle.toggled.connect(self.definition.setVisible)
        self.definition_toggle.toggled.connect(lambda checked: self.definition_toggle.setText(
            self.tr_text("收起 CRS 定义", "Hide full CRS definition") if checked
            else self.tr_text("查看完整 CRS 定义", "Show full CRS definition")))
        details_layout.addWidget(self.definition)
        details_layout.addStretch(1)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        layout.addWidget(self.buttons)
        self.buttons.button(QDialogButtonBox.Ok).setText(self.tr_text("使用此 CRS", "Use this CRS"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(self.tr_text("取消", "Cancel"))
        self.search.returnPressed.connect(self.find_crs)
        self.buttons.accepted.connect(self.accept_selection)
        self.buttons.rejected.connect(self.reject)
        self.results.currentItemChanged.connect(self.show_definition)
        self.results.itemDoubleClicked.connect(self.accept_selection)
        self.results.itemActivated.connect(self.accept_selection)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.find_crs)
        self.search.textChanged.connect(lambda: self.timer.start())
        self.find_crs()

    def tr_text(self, zh, en):
        return zh if self.zh else en

    def resizeEvent(self, event):
        self.splitter.setOrientation(Qt.Vertical if event.size().width() < 800 else Qt.Horizontal)
        super().resizeEvent(event)

    def recent(self):
        try:
            data = json.loads(config_path("recent_crs.json").read_text(encoding="utf-8"))
            return [entry for entry in data if isinstance(entry, str)][:10] if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def add_crs(self, definition):
        crs = CRS.from_user_input(definition)
        if crs.is_compound or not (crs.is_geographic or crs.is_projected or crs.is_geocentric):
            return
        authority = crs.to_authority()
        identifier = ":".join(authority) if authority else self.tr_text("自定义", "Custom")
        item = QTreeWidgetItem([identifier, crs.name, crs.type_name])
        item.setData(0, Qt.UserRole, definition)
        self.results.addTopLevelItem(item)

    def find_crs(self):
        text = self.search.text().strip()
        self.results.clear()
        self.definition.clear()
        self.crs_summary.clear()
        self.message.clear()
        if not text:
            for definition in dict.fromkeys([self.selected_crs, *self.recent(), *self.COMMON]):
                try:
                    self.add_crs(definition)
                except (ValueError, CRSError):
                    continue
        else:
            try:
                self.add_crs(f"EPSG:{text}" if text.isdigit() else text)
            except (ValueError, CRSError):
                # The catalog is loaded only on the first name search, never at startup.
                if self._catalog is None:
                    self._catalog = database.query_crs_info(auth_name="EPSG", allow_deprecated=False)
                aliases = {'北京': 'beijing', '西安': "xian", '国家大地': 'cgcs2000',
                           '中国': 'china', '墨卡托': 'mercator', '高斯': 'gauss'}
                query = text.casefold()
                for keyword, translated in aliases.items():
                    query = query.replace(keyword, translated)
                terms = query.split()
                for info in self._catalog:
                    if all(term in f"{info.name} {info.code}".casefold() for term in terms):
                        self.add_crs(f"EPSG:{info.code}")
                        if self.results.topLevelItemCount() == 80:
                            break
        if self.results.topLevelItemCount():
            self.results.setCurrentItem(self.results.topLevelItem(0))
            self.message.setText(self.tr_text(
                f"{self.results.topLevelItemCount()} 个结果（最多 80）；空搜索显示当前、最近及常用 CRS。",
                f"{self.results.topLevelItemCount()} results (up to 80); clear search for current, recent and common CRS."))
        else:
            self.message.setText(self.tr_text("没有匹配的受支持 CRS，请检查名称或定义。", "No supported CRS found. Check the name or definition."))
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(self.results.topLevelItemCount() > 0)

    def show_definition(self, item, previous=None):
        if item is None:
            return
        crs = CRS.from_user_input(item.data(0, Qt.UserRole))
        area = crs.area_of_use
        code = crs.to_authority()
        code_text = ":".join(code) if code else self.tr_text("自定义 CRS", "Custom CRS")
        area_text = area.name if area else self.tr_text("未报告", "Not reported")
        axes = ', '.join(f'{axis.name} ({axis.unit_name})' for axis in crs.axis_info)
        axes = axes or self.tr_text('未报告', 'Not reported')
        details = self.tr_text(
            f"{crs.name}\n{code_text} · {crs.type_name}\n坐标轴 / 单位：{axes}\n适用区域：{area_text}",
            f"{crs.name}\n{code_text} · {crs.type_name}\nAxes / units: {axes}\nArea of use: {area_text}",
        )
        self.crs_summary.setToolTip(details)
        self.crs_summary.setText(details)
        self.definition.setPlainText(crs.to_wkt(pretty=True))

    def accept_selection(self, *args):
        item = self.results.currentItem()
        if item is None:
            return
        self.selected_crs = item.data(0, Qt.UserRole)
        recent = list(dict.fromkeys([self.selected_crs, *self.recent()]))[:10]
        try:
            config_path("recent_crs.json").write_text(json.dumps(recent, ensure_ascii=False), encoding="utf-8")
        except OSError as exc:
            self.message.setText(str(exc))
            return
        self.accept()
