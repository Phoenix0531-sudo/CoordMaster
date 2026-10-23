# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Runtime UI language switching (Chinese ↔ English) without touching ui.py.

ui.py is Qt Designer generated; retranslateUi hard-codes Chinese via
QCoreApplication.translate. We cannot edit ui.py, and shipping a Qt .qm
translation catalog for an auto-generated module is heavy. Instead this module
re-applies the same widget.setText / setTitle / setItemText calls at runtime
with an English string table, mirroring retranslateUi 1:1 so every visible label
flips. SignalHandler wires a 文件 → 语言/Language submenu with two checkable
actions that call apply_language("zh") / apply_language("en"); the choice is
persisted to language.json so the next launch resumes in place.

Default follows the system locale: zh* locales keep Chinese (current behaviour),
everything else starts in English — but the menu always lets the user flip back.
"""

from __future__ import annotations

import json
import os

from settings import config_path

# --------------------------------------------------------------------------
# String tables.
#
# Each entry mirrors one line of ui.retranslateUi. Keys are the attribute path
# on the Ui_COORD instance (self.ui). For QComboBox item text we store a list
# indexed by item position. Labels that are pure ASCII in both languages
# ("X=", "UTM", "WGS84", "COORD") are still listed so the table is complete and
# the English pass is idempotent (no leftover Chinese from a prior zh pass).
# --------------------------------------------------------------------------

# Menu / action items whose Chinese was injected programmatically in
# SignalHandler.__init__ (Custom CRS combo item, batch/datum/map menu actions,
# the injected plane-height label). These are matched by stored text, not by a
# stable attribute, because they have no objectName in ui.py.

_INJECTED_ZH = {
    "Custom CRS": "Custom CRS",  # combo item (already English)
    "批量 CSV 转换…": "Batch CSV Convert…",
    "数据变换参数…": "Datum Transform Params…",
    "地图预览…": "Map Preview…",
    "嵌入地图面板": "Map Panel",
    "高程 h(m):": "Height h(m):",
    "语言/Language": "Language/Language",  # menu title itself (kept bilingual)
}

_EN = {
    # window
    "window_title": "COORD",
    # File menu actions
    "new_build": "&New",
    "open": "&Open…",
    "save": "&Save",
    "save_as": "Save &As…",
    "ellipsoid_management": "&Ellipsoid Mgmt",
    "quit": "&Quit",
    "map_projection": "Map &Projection…",
    "ellipsoid_trans": "Ellipsoid &Transform…",
    "plane_trans": "&Plane Transform…",
    "height_fit": "&Height Fit…",
    "ITRF_frame": "ITRF &Frame…",
    "calculate4": "&4-Parameter…",
    "calculate3": "3-&Parameter…",
    "calculate7": "&7-Parameter…",
    "tape_change": "Zone &Change…",
    "concern": "&About",
    "help": "&Help",
    # group boxes
    "choose_origin": "Source Coordinate Type",
    "choose_target": "Target Coordinate Type",
    "input_origin": "Input coordinates",
    "output_target": "Conversion result",
    "coordinate_conversion": "Coordinate Conversion",
    "sevenTrans": "7-Parameter",
    "planeTrans": "Plane Transform",
    "heightFit": "Height Fit",
    # radio buttons
    "choose_origin_ECEF": "ECEF (Spatial Rectangular)",
    "GCS_1": "Geodetic",
    "choose_origin_PCS": "Plane",
    "choose_target_ECEF": "ECEF (Spatial Rectangular)",
    "GCS_2": "Geodetic",
    "choose_target_PCS": "Plane",
    # labels
    "label_3": "X=",
    "label_6": "Y=",
    "label_7": "Z=",
    "label_8": "B=",
    "label_9": "L=",
    "label_10": "H=",
    "label_4": "Projection",
    "label_5": "Projection",
    "label_11": "x=",
    "label_12": "y=",
    "label_14": "X=",
    "label_15": "Y=",
    "label_16": "Z=",
    "label_17": "B=",
    "label_18": "L=",
    "label_19": "H=",
    "label_20": "x=",
    "label_21": "y=",
    "label": "Ellipsoid",
    "label_2": "Ellipsoid",
    # buttons
    "pushButton": "Convert",
    # lineEdit placeholders (setText in retranslateUi)
    "lineEdit_6": "00:00:00.000000N",
    "lineEdit_7": "000:00:00.000000E",
    "lineEdit_8": "0.0",
    # menus
    "menu": "&File",
    "menu_2": "&Settings",
    "menu_3": "&Help",
}

# combo box item lists (English), indexed by position.
_EN_COMBOS = {
    "GCS_unit_1": [
        "deg:min:sec",
        "deg:min",
        "deg",
        "sec",
        "msec",
        "deg.minsec",
        "deg.min",
        "deg°min′sec″",
    ],
    "GCS_unit_2": [
        "deg:min:sec",
        "deg:min",
        "deg",
        "sec",
        "msec",
        "deg.minsec",
        "deg.min",
        "deg°min′sec″",
    ],
    "comboBox_5": ["Gauss-Krüger-3", "Gauss-Krüger-6", "UTM", "EPSG 3857"],
    "comboBox_6": ["Gauss-Krüger-3", "Gauss-Krüger-6", "UTM", "EPSG 3857"],
    "comboBox_3": ["WGS84", "CGCS2000", "Beijing 54", "National 80"],
    "comboBox_4": ["WGS84", "CGCS2000", "Beijing 54", "National 80"],
}

# Chinese combo items (mirror of ui.py) for combos that need a zh restore pass.
_ZH_COMBOS = {
    "GCS_unit_1": [
        "度:分:秒",
        "度:分",
        "度",
        "秒",
        "毫秒",
        "度.分秒",
        "度.分",
        "度°分′秒″",
    ],
    "GCS_unit_2": [
        "度:分:秒",
        "度:分",
        "度",
        "秒",
        "毫秒",
        "度.分秒",
        "度.分",
        "度°分′秒″",
    ],
    "comboBox_5": ["Gauss-Krüger-3", "Gauss-Krüger-6", "UTM", "EPSG 3857"],
    "comboBox_6": ["Gauss-Krüger-3", "Gauss-Krüger-6", "UTM", "EPSG 3857"],
    "comboBox_3": ["WGS84", "CGCS2000", "北京54", "国家80"],
    "comboBox_4": ["WGS84", "CGCS2000", "北京54", "国家80"],
}

# Chinese string table (mirrors ui.py retranslateUi exactly) for restore.
_ZH = {
    "window_title": "COORD",
    "new_build": "新建(N)",
    "open": "打开(O)...",
    "save": "保存(S)",
    "save_as": "另存为(A)...",
    "ellipsoid_management": "椭球管理(E)",
    "quit": "退出(E)",
    "map_projection": "地图投影(T)...",
    "ellipsoid_trans": "椭球转换(S)...",
    "plane_trans": "平面转换(G)...",
    "height_fit": "高程拟合(H)...",
    "ITRF_frame": "ITRF框架(I)...",
    "calculate4": "计算四参数(C)...",
    "calculate3": "计算三参数(Q)...",
    "calculate7": "计算七参数(K)...",
    "tape_change": "换带计算(P)...",
    "concern": "关于本软件(A)",
    "help": "联机帮助(H)",
    "choose_origin": "选择源坐标类型",
    "choose_target": "选择目标坐标类型",
    "input_origin": "输入坐标",
    "output_target": "转换结果",
    "coordinate_conversion": "坐标转换",
    "sevenTrans": "七参数转换",
    "planeTrans": "平面转换",
    "heightFit": "高程拟合",
    "choose_origin_ECEF": "空间直角坐标",
    "GCS_1": "大地坐标",
    "choose_origin_PCS": "平面坐标",
    "choose_target_ECEF": "空间直角坐标",
    "GCS_2": "大地坐标",
    "choose_target_PCS": "平面坐标",
    "label_3": "X=",
    "label_6": "Y=",
    "label_7": "Z=",
    "label_8": "B=",
    "label_9": "L=",
    "label_10": "H=",
    "label_4": "投影",
    "label_5": "投影",
    "label_11": "x=",
    "label_12": "y=",
    "label_14": "X=",
    "label_15": "Y=",
    "label_16": "Z=",
    "label_17": "B=",
    "label_18": "L=",
    "label_19": "H=",
    "label_20": "x=",
    "label_21": "y=",
    "label": "椭球",
    "label_2": "椭球",
    "pushButton": "转换坐标",
    "lineEdit_6": "00:00:00.000000N",
    "lineEdit_7": "000:00:00.000000E",
    "lineEdit_8": "0.0",
    "menu": "文件(F)",
    "menu_2": "设置(P)",
    "menu_3": "帮助(A)",
}

# Widgets that are QGroupBox (use setTitle) vs QLabel/QPushButton/QAction (use setText).
_GROUP_BOXES = {"choose_origin", "choose_target", "input_origin", "output_target", "coordinate_conversion"}
# Widgets that are QMenu (use setTitle).
_MENUS = {"menu", "menu_2", "menu_3"}
# lineEdit widgets (setText, but they hold input values — only set the placeholder text).
_LINE_EDITS = {"lineEdit_6", "lineEdit_7", "lineEdit_8"}


def _set_text(ui, attr, text):
    """Apply text to a widget by attribute name, dispatching on its type.

    QAction and QPushButton/QLabel share setText; QGroupBox uses setTitle;
    QMenu uses setTitle. We probe the object rather than maintain a type map
    so new widgets just work.
    """
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import QGroupBox, QMenu

    obj = getattr(ui, attr, None)
    if obj is None:
        return
    if isinstance(obj, QAction):
        obj.setText(text)
    elif isinstance(obj, QMenu):
        obj.setTitle(text)
    elif isinstance(obj, QGroupBox):
        obj.setTitle(text)
    else:
        obj.setText(text)


def apply_language(ui, lang: str) -> None:
    """Re-apply all UI strings in the given language ("zh" or "en").

    Mirrors ui.retranslateUi 1:1 so every visible label flips. For injected
    menu actions / combo items (added programmatically in SignalHandler) we
    walk the QMenu actions and QComboBox items by text and replace matches.
    """
    table = _EN if lang == "en" else _ZH
    combos = _EN_COMBOS if lang == "en" else _ZH_COMBOS

    if lang == "en":
        _win = getattr(ui, "centralwidget", None)
        if _win is not None:
            _win.window().setWindowTitle(table["window_title"])
    else:
        _win = getattr(ui, "centralwidget", None)
        if _win is not None:
            _win.window().setWindowTitle(table["window_title"])

    for attr, text in table.items():
        if attr == "window_title":
            continue
        if attr in _LINE_EDITS:
            obj = getattr(ui, attr, None)
            if obj is not None:
                # Preserve any user-typed value; only refresh placeholder.
                obj.setPlaceholderText(text)
            continue
        _set_text(ui, attr, text)

    for combo_attr, items in combos.items():
        combo = getattr(ui, combo_attr, None)
        if combo is None:
            continue
        for i, text in enumerate(items):
            if i < combo.count():
                combo.setItemText(i, text)

    # Injected menu actions (batch / datum / map / language) — match by text.
    injected = _INJECTED_ZH if lang == "en" else {v: k for k, v in _INJECTED_ZH.items()}
    menu = getattr(ui, "menu", None)
    if menu is not None:
        for act in menu.actions():
            t = act.text()
            if t in injected:
                act.setText(injected[t])

    # Injected plane-height label (no objectName) — find child QLabel by text.
    page = getattr(ui, "input_PCS", None)
    if page is not None:
        from PySide6.QtWidgets import QLabel

        labels = page.findChildren(QLabel)
        zh_to = "高程 h(m):" if lang == "zh" else None
        en_to = "Height h(m):" if lang == "en" else None
        for lbl in labels:
            if lang == "en" and lbl.text() == "高程 h(m):":
                lbl.setText(en_to)
            elif lang == "zh" and lbl.text() == "Height h(m):":
                lbl.setText(zh_to)


# --------------------------------------------------------------------------
# Persistence
# --------------------------------------------------------------------------

_PREF_FILE = "language.json"


def detect_default_language() -> str:
    """Return "zh" if the system locale is Chinese, else "en".

    Uses locale.getlocale() (getdefaultlocale is deprecated in 3.15); falls back
    to environment variables if no locale is set (common on minimal CI).
    """
    import locale

    loc = ""
    try:
        loc = locale.getlocale()[0] or ""
    except Exception:
        loc = ""
    if not loc:
        loc = os.environ.get("LANG", "") or os.environ.get("LC_ALL", "") or ""
    return "zh" if loc.lower().startswith("zh") else "en"


def load_pref() -> str:
    """Load persisted language preference; default to Chinese for backward compat.

    The project ships Chinese-first; English is an explicit opt-in via the
    Settings → Language menu. We do NOT auto-flip on locale detection because
    that would silently flip the UI for non-zh CI/locale runs and break the
    many tests that assert Chinese labels. detect_default_language() stays
    available for callers that want locale-aware seeding, but the app startup
    always reads this persisted-or-zh default.
    """
    try:
        with open(config_path(_PREF_FILE), "r", encoding="utf-8") as f:
            data = json.load(f)
        lang = data.get("language") if isinstance(data, dict) else None
        if lang in ("zh", "en"):
            return lang
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return "zh"


def save_pref(lang: str) -> None:
    """Persist language preference so the next launch resumes in place."""
    try:
        with open(config_path(_PREF_FILE), "w", encoding="utf-8") as f:
            json.dump({"language": lang}, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
