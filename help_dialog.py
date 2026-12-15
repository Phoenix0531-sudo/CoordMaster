# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Task-oriented, bilingual help window for CoordMaster."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

# Each entry: navigation label, page title, introduction, (heading, body, example).
_GUIDE = {
    "zh": [
        (
            "快速开始", "单点坐标转换", "选择坐标系、输入坐标，再查看和复制结果。",
            [
                ("选择坐标参考系", "点击源或目标 CRS 卡片，按 EPSG 编号、名称或完整 CRS 定义查找。中间的交换按钮可以互换源和目标坐标系。",
                 "示例  EPSG:4326 → EPSG:4978"),
                ("输入坐标", "地理坐标依界面顺序填写纬度、经度及可选椭球高；支持十进制度和度分秒格式。投影坐标与空间直角坐标按界面显示的字段和单位输入。",
                 "纬度 39.912055  /  39:54:43.39N\n经度 116.404167  /  116:24:15E"),
                ("转换与复制", "点击底部“转换”。如需核对采用的转换操作，展开“转换信息”查看适用区域与标称精度。转换成功后，使用“复制结果”复制当前结果。",
                 "Ctrl+Enter  转换       Ctrl+Shift+C  复制结果"),
            ],
        ),
        (
            "批量 CSV", "批量坐标转换", "使用一个 CSV 文件批量处理坐标，并保留可追溯的原始数据。",
            [
                ("导入与预览", "打开顶部“批量转换”，选择输入 CSV。界面会显示前 8 行用于确认内容，并根据表头尝试识别坐标列。",
                 "示例表头  id,lon,lat,height"),
                ("映射坐标列", "分别指定经纬度或 X/Y 坐标列，确认“首行为表头”是否正确。高度在二维转换中可选；需要第三维或手动七参数时应提供正确高度，不要用 0 代替未知值。",
                 "地理坐标：纬度 → lat   经度 → lon   高度 → height"),
                ("选择输出并执行", "默认保留原始列并追加转换结果，也可以选择仅输出坐标。指定输出路径后开始转换；任务执行中可取消，成功完成前不会替换已有输出文件。",
                 "输出选项  保留原始列并追加结果（默认）"),
            ],
        ),
        (
            "CRS 与精度", "坐标参考系统与基准参数", "理解坐标类型和转换方式，有助于判断结果是否符合实际用途。",
            [
                ("区分坐标类型", "地理坐标通常以经纬度表示；投影坐标通常使用东、北方向的平面坐标；ECEF 使用空间直角 X/Y/Z。输入栏会随 CRS 类型切换。",
                 "EPSG:4326  地理坐标     EPSG:4978  ECEF"),
                ("检查转换操作", "同一组 CRS 可能存在多种坐标操作。展开主窗口的“转换信息”，查看本次操作的描述、适用区域、标称精度及是否采用近似操作。",
                 "工程成果请按项目要求核对所用基准和参数。"),
                ("高度与手动七参数", "椭球高不等于高程基准转换。手动 Helmert 七参数在“设置 → 基准转换参数”中配置，需明确启用；保存参数本身不会在下次启动时自动启用。",
                 "手动参数启用后，主窗口底部会显示当前模式。"),
            ],
        ),
        (
            "手动七参数", "手动 Helmert 操作", "先核对参数来源与适用范围，再单独保存和启用。",
            [
                ("参数与约定", "平移 dx、dy、dz 使用米；旋转 rx、ry、rz 使用角秒；尺度 s 使用 ppm。选择参数来源规定的位置向量或坐标框架约定，以及正向或逆向。", None),
                ("保存与启用", "在设置中打开基准转换参数，填写参数后可单独保存；保存不会切换当前模式。勾选启用后应用模式，取消勾选并应用可关闭。重启不会自动启用。", None),
                ("可复核示例", "源与目标均为未绑定 WGS84 ECEF，正向位置向量约定，dx = 1 m，其余参数为零时，输入 (6378137, 0, 0) 得到 (6378138, 0, 0)。这是测试示例，不代表真实基准参数。", None),
            ],
        ),
        (
            "快捷键与问答", "快捷键与常见问题", "常用操作和容易遇到的输入问题集中在这里。",
            [
                ("键盘快捷键", "在主窗口可使用键盘快速完成转换和复制。帮助窗口可通过右上角“帮助”或 F1 打开。",
                 "Ctrl+Enter  转换\nCtrl+Shift+C  复制结果\nF1  打开帮助"),
                ("为什么“复制结果”不可用？", "首次进入页面或修改输入、CRS 后，旧结果会失效。重新执行一次成功的转换后，即可复制新结果。",
                 None),
                ("找不到 CRS 或度分秒输入报错？", "可按 EPSG 编号搜索，或在 CRS 选择窗口输入完整定义。度分秒可采用“39:54:43.39N”一类格式，并检查正负号及经纬度顺序。",
                 None),
                ("批量执行中途取消会怎样？", "使用“取消任务”请求中断。已存在的输出文件会保留；请等待取消状态完成，再重新执行任务。",
                 None),
            ],
        ),
    ],
    "en": [
        (
            "Getting started", "Convert a single point", "Choose reference systems, enter coordinates, then review and copy the result.",
            [
                ("Choose the reference systems", "Select the source or target CRS card, then search by EPSG code, name, or full CRS definition. Use the swap button to exchange the two systems.",
                 "Example  EPSG:4326 → EPSG:4978"),
                ("Enter coordinates", "For geographic coordinates, enter latitude, longitude, and optional ellipsoidal height in the order shown. Decimal degrees and DMS are supported. Other CRS types use the displayed axes and units.",
                 "Latitude 39.912055  /  39:54:43.39N\nLongitude 116.404167  /  116:24:15E"),
                ("Convert and copy", "Select Convert in the footer. Expand Operation details to review the chosen operation, area of use, and reported accuracy. After conversion, copy the current values.",
                 "Ctrl+Enter  Convert       Ctrl+Shift+C  Copy results"),
            ],
        ),
        (
            "Batch CSV", "Batch coordinate conversion", "Transform coordinates from CSV while retaining the original data.",
            [
                ("Import and preview", "Open Batch conversion and select an input CSV. The first eight rows are shown for review, and coordinate columns are suggested when headers are recognized.",
                 "Example header  id,lon,lat,height"),
                ("Map coordinate columns", "Select the latitude/longitude or X/Y columns and verify whether the first row is a header. Height is optional for 2D conversions; supply a valid height for operations that require a third dimension, rather than replacing unknown values with zero.",
                 "Geographic: latitude → lat   longitude → lon   height → height"),
                ("Export and run", "By default, original columns are preserved and result columns appended. You can also export coordinates only. Select an output path, then start; cancellation preserves the prior output file.",
                 "Default  Preserve original columns and append results"),
            ],
        ),
        (
            "CRS and accuracy", "Reference systems and datum parameters", "Match the operation to the coordinate systems and accuracy requirements of your project.",
            [
                ("Coordinate types", "Geographic coordinates use latitude and longitude; projected coordinates usually use planar easting/northing; ECEF uses Cartesian X/Y/Z. Fields adapt to the selected CRS.",
                 "EPSG:4326  Geographic     EPSG:4978  ECEF"),
                ("Review the operation", "More than one operation may exist for a CRS pair. Expand Operation details for the description, area of use, reported accuracy, and any approximate operation indicator.",
                 "Verify the datum and parameters required by your project."),
                ("Height and manual Helmert", "Ellipsoidal height is not a vertical datum conversion. Configure manual seven-parameter Helmert transformations in Settings → Datum transformation parameters and explicitly enable them. Saved parameters are not enabled automatically at next launch.",
                 "The footer shows the active manual mode when enabled."),
            ],
        ),
        (
            "Manual Helmert", "Manual Helmert operation", "Verify parameter provenance and area of use before saving or enabling.",
            [
                ("Parameters and convention", "Translations dx, dy, dz use metres; rotations rx, ry, rz use arcseconds; scale s uses ppm. Select the position-vector or coordinate-frame convention and forward or inverse direction specified by the parameter source.", None),
                ("Save and enable", "Open datum parameters in Settings. Save parameters separately; saving does not change the active mode. Check enable and apply the mode; uncheck and apply to disable. It is not automatically enabled on restart.", None),
                ("Checkable example", "With unbound WGS84 ECEF as both source and target, forward position-vector convention, dx = 1 m and all other parameters zero, input (6378137, 0, 0) yields (6378138, 0, 0). This is a test example, not real datum parameters.", None),
            ],
        ),
        (
            "Shortcuts and FAQ", "Keyboard shortcuts and FAQs", "Quick answers to common workflows and input problems.",
            [
                ("Keyboard shortcuts", "Use keyboard shortcuts in the main window. Open this guide with Help in the header or F1.",
                 "Ctrl+Enter  Convert\nCtrl+Shift+C  Copy results\nF1  Open help"),
                ("Why is Copy results disabled?", "Starting a new session or changing inputs/CRS invalidates the previous result. Convert successfully again to copy updated values.",
                 None),
                ("CRS not found, or DMS rejected?", "Search by EPSG code or enter a complete definition in the CRS picker. Try a DMS value such as 39:54:43.39N, and check signs and coordinate order.",
                 None),
                ("What if batch conversion is cancelled?", "Use Cancel task to request interruption. Existing output files are preserved; wait until cancellation completes before retrying.",
                 None),
            ],
        ),
    ],
}


class HelpDialog(QDialog):
    """Non-modal, searchable reference manual with a native desktop layout."""

    def __init__(self, language="zh", parent=None):
        super().__init__(parent)
        self.language = "zh" if language == "zh" else "en"
        self.setObjectName("coordHelpDialog")
        self.setWindowTitle("CoordMaster · 帮助中心" if self.language == "zh"
                            else "CoordMaster · Help")
        self.setMinimumSize(660, 470)
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        self.resize(min(880, int(available.width() * 0.9)) if available else 880,
                    min(620, int(available.height() * 0.86)) if available else 620)
        self.setModal(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        topbar = QFrame()
        topbar.setObjectName("helpTopbar")
        topbar_layout = QHBoxLayout(topbar)
        topbar_layout.setContentsMargins(25, 13, 25, 13)
        topbar_layout.setSpacing(12)
        app_title = QLabel("CoordMaster")
        app_title.setObjectName("helpAppTitle")
        topbar_layout.addWidget(app_title)
        breadcrumb = QLabel("/  " + ("使用帮助" if self.language == "zh" else "User guide"))
        breadcrumb.setObjectName("helpBreadcrumb")
        topbar_layout.addWidget(breadcrumb)
        topbar_layout.addStretch(1)
        shortcut = QLabel("F1")
        shortcut.setObjectName("helpShortcut")
        topbar_layout.addWidget(shortcut)
        layout.addWidget(topbar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("helpSidebar")
        sidebar.setFixedWidth(214)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 22, 16, 14)
        sidebar_layout.setSpacing(12)
        nav_label = QLabel("帮助主题" if self.language == "zh" else "Topics")
        nav_label.setObjectName("helpNavLabel")
        sidebar_layout.addWidget(nav_label)
        self.search_box = QLineEdit()
        self.search_box.setObjectName("helpSearch")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.setPlaceholderText("搜索帮助" if self.language == "zh" else "Search help")
        sidebar_layout.addWidget(self.search_box)
        self.navigation = QListWidget()
        self.navigation.setObjectName("helpNavigationList")
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.navigation.setFocusPolicy(Qt.StrongFocus)
        sidebar_layout.addWidget(self.navigation, 1)
        self.search_hint = QLabel("没有匹配的帮助主题" if self.language == "zh"
                                  else "No matching topics")
        self.search_hint.setObjectName("helpSearchHint")
        self.search_hint.setWordWrap(True)
        self.search_hint.hide()
        sidebar_layout.addWidget(self.search_hint)
        self.pages = QStackedWidget()
        self.pages.setObjectName("helpPages")
        self.empty_result = QLabel("没有找到相关内容。\n请尝试其他关键词。" if self.language == "zh"
                                   else "No matching content.\nTry another search.")
        self.empty_result.setObjectName("helpEmptyResult")
        self.empty_result.setAlignment(Qt.AlignCenter)
        self.empty_result.hide()
        right_pane = QWidget()
        right_pane.setObjectName("helpRightPane")
        right_layout = QVBoxLayout(right_pane)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        right_layout.addWidget(self.pages, 1)
        right_layout.addWidget(self.empty_result, 1)
        body.addWidget(sidebar)
        body.addWidget(right_pane, 1)
        layout.addLayout(body, 1)

        self._search_index = []
        for nav_name, heading, intro, sections in _GUIDE[self.language]:
            item = QListWidgetItem(nav_name)
            item.setSizeHint(QSize(160, 41))
            self.navigation.addItem(item)
            self.pages.addWidget(self._build_page(heading, intro, sections))
            search_text = " ".join(
                [nav_name, heading, intro]
                + [str(value) for section in sections for value in section if value]
            )
            self._search_index.append(search_text.casefold())
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.navigation.setCurrentRow(0)
        self.search_box.textChanged.connect(self._filter_topics)
        find_shortcut = QShortcut(QKeySequence.Find, self)
        find_shortcut.activated.connect(self.search_box.setFocus)

        footer_bar = QFrame()
        footer_bar.setObjectName("helpFooterBar")
        footer = QHBoxLayout(footer_bar)
        footer.setContentsMargins(25, 10, 25, 10)
        footer_label = QLabel("离线帮助  ·  Ctrl+F 搜索" if self.language == "zh"
                              else "Offline help  ·  Ctrl+F to search")
        footer_label.setObjectName("helpFooter")
        footer.addWidget(footer_label, 1)
        about_button = QPushButton('关于' if self.language == 'zh' else 'About')
        about_button.setObjectName('helpAboutButton')
        about_button.clicked.connect(self._show_about)
        footer.addWidget(about_button)
        close_button = QPushButton("关闭" if self.language == "zh" else "Close")
        close_button.setObjectName("helpCloseButton")
        close_button.setMinimumWidth(88)
        close_button.clicked.connect(self.close)
        footer.addWidget(close_button)
        layout.addWidget(footer_bar)
        self.apply_theme()
        self.navigation.setFocus()

    def _show_about(self):
        from importlib.metadata import PackageNotFoundError, version

        try:
            release = version('coordmaster')
        except PackageNotFoundError:
            release = '—'
        description = ('离线坐标转换工具。许可：MIT。' if self.language == 'zh'
                       else 'Offline coordinate conversion. License: MIT.')
        QMessageBox.about(self, 'CoordMaster',
                          f'CoordMaster {release}\n{description}\n'
                          'https://github.com/Phoenix0531-sudo/CoordMaster')

    def _filter_topics(self, query):
        """Filter by category and article text, keeping selected content in sync."""
        needle = query.strip().casefold()
        matches = []
        for row, index_text in enumerate(self._search_index):
            matched = needle in index_text
            self.navigation.item(row).setHidden(not matched)
            if matched:
                matches.append(row)
        no_match = not matches
        self.search_hint.setVisible(no_match)
        self.empty_result.setVisible(no_match)
        self.pages.setVisible(not no_match)
        if matches and self.navigation.currentRow() not in matches:
            self.navigation.setCurrentRow(matches[0])
        elif no_match:
            self.navigation.clearSelection()

    def _build_page(self, heading, intro, sections):
        scroll = QScrollArea()
        scroll.setObjectName("helpScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        content.setObjectName("helpPageContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(34, 30, 38, 30)
        content_layout.setSpacing(0)

        title = QLabel(heading)
        title.setObjectName("helpPageTitle")
        content_layout.addWidget(title)
        content_layout.addSpacing(9)
        summary = QLabel(intro)
        summary.setObjectName("helpPageIntro")
        summary.setWordWrap(True)
        content_layout.addWidget(summary)
        content_layout.addSpacing(20)

        for index, (section_title, description, example) in enumerate(sections):
            if index:
                divider = QFrame()
                divider.setObjectName("helpSectionDivider")
                divider.setFixedHeight(1)
                content_layout.addSpacing(16)
                content_layout.addWidget(divider)
                content_layout.addSpacing(16)
            section = QWidget()
            section.setObjectName("helpSection")
            section_layout = QVBoxLayout(section)
            section_layout.setContentsMargins(0, 0, 0, 0)
            section_layout.setSpacing(9)
            section_heading = QLabel(section_title)
            section_heading.setObjectName("helpSectionTitle")
            section_layout.addWidget(section_heading)
            paragraph = QLabel(description)
            paragraph.setObjectName("helpParagraph")
            paragraph.setWordWrap(True)
            paragraph.setTextInteractionFlags(Qt.TextSelectableByMouse)
            section_layout.addWidget(paragraph)
            if example:
                example_shell = QWidget()
                example_shell.setObjectName("helpExampleShell")
                example_layout = QVBoxLayout(example_shell)
                example_layout.setContentsMargins(13, 9, 12, 9)
                sample = QLabel(example)
                sample.setObjectName("helpExample")
                sample.setWordWrap(True)
                sample.setTextInteractionFlags(Qt.TextSelectableByMouse)
                example_layout.addWidget(sample)
                section_layout.addWidget(example_shell)
            content_layout.addWidget(section)

        content_layout.addStretch(1)
        scroll.setWidget(content)
        return scroll

    def apply_theme(self):
        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        surface = "#1f2227" if dark else "#ffffff"
        sidebar = "#111827" if dark else "#f4f4f5"
        subtle = "#2b3038" if dark else "#f4f6f8"
        text = "#f9fafb" if dark else "#111827"
        muted = "#a6afb9" if dark else "#636c78"
        border = "#3a414a" if dark else "#e2e5e9"
        accent = "#93b4ff" if dark else "#2563eb"
        selected = "#323b46" if dark else "#e8eef5"
        hover = "#30363f" if dark else "#ebedf1"
        self.setStyleSheet(f"""
            QDialog#coordHelpDialog, QWidget#helpRightPane {{
                background: {surface}; color: {text};
            }}
            QFrame#helpTopbar {{
                background: {surface}; border: none;
                border-bottom: 1px solid {border};
            }}
            QLabel#helpAppTitle {{
                color: {text}; font-size: 15px; font-weight: 600;
            }}
            QLabel#helpBreadcrumb, QLabel#helpShortcut, QLabel#helpFooter {{
                color: {muted}; font-size: 13px;
            }}
            QFrame#helpSidebar {{
                background: {sidebar}; border: none;
                border-right: 1px solid {border};
            }}
            QLabel#helpNavLabel {{
                color: {text}; font-size: 14px; font-weight: 600;
            }}
            QLineEdit#helpSearch {{
                background: {surface}; border: 1px solid {border};
                border-radius: 14px; min-height: 33px;
                color: {text}; padding: 2px 9px; font-size: 13px;
            }}
            QLineEdit#helpSearch:focus {{
                border-color: {accent};
            }}
            QListWidget#helpNavigationList {{
                background: transparent; border: none; outline: none;
                font-size: 14px;
            }}
            QListWidget#helpNavigationList::item {{
                color: {text}; background: transparent;
                border: none; border-left: 3px solid transparent;
                border-radius: 4px; padding: 7px 10px; margin: 1px 0;
            }}
            QListWidget#helpNavigationList::item:hover {{
                background: {hover};
            }}
            QListWidget#helpNavigationList::item:selected {{
                color: {accent}; background: {selected};
                border-left: 3px solid {accent}; font-weight: 600;
            }}
            QScrollArea#helpScroll, QWidget#helpPageContent {{
                background: {surface}; border: none;
            }}
            QLabel#helpPageTitle {{
                color: {text}; font-size: 27px; font-weight: 700;
            }}
            QLabel#helpPageIntro, QLabel#helpSearchHint {{
                color: {muted}; font-size: 13px;
            }}
            QLabel#helpSectionTitle {{
                color: {text}; font-size: 15px; font-weight: 600;
            }}
            QLabel#helpParagraph {{ color: {text}; font-size: 14px; }}
            QFrame#helpSectionDivider {{
                background: {border}; border: none;
            }}
            QWidget#helpExampleShell {{
                background: {subtle}; border: none;
                border-left: 3px solid {border}; border-radius: 2px;
            }}
            QLabel#helpExample {{
                color: {muted}; background: transparent; font-size: 13px;
            }}
            QLabel#helpEmptyResult {{
                color: {muted}; font-size: 14px;
            }}
            QFrame#helpFooterBar {{
                background: {surface}; border: none;
                border-top: 1px solid {border};
            }}
            QPushButton#helpAboutButton, QPushButton#helpCloseButton {{
                color: {text}; background: {surface};
                border: 1px solid {border}; border-radius: 6px;
                min-height: 33px; padding: 2px 14px; font-size: 13px;
            }}
            QPushButton#helpAboutButton:hover, QPushButton#helpCloseButton:hover {{
                background: {hover}; border-color: {muted};
            }}
            QPushButton#helpAboutButton:focus, QPushButton#helpCloseButton:focus {{
                border-color: {accent};
            }}
        """)
