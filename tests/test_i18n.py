# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Regression tests for runtime UI language switching (i18n).

Covers:
  - apply_language("en") flips every visible ui.py label, menu title, combo
    item, and button to English; apply_language("zh") restores Chinese.
  - Injected plane-height label (no objectName) is translated by text match.
  - Injected menu actions (batch/datum/map/language) are translated by text.
  - Custom-CRS combo item stays "Custom CRS" in both languages.
  - load_pref / save_pref round-trip; missing/corrupt file -> locale default.
  - detect_default_language follows system locale prefix.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _ensure_qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def _make_window(tmp_path, monkeypatch):
    """Build a real MainWindow + SignalHandler with its json files isolated in tmp_path."""
    _ensure_qt_app()
    monkeypatch.chdir(tmp_path)
    import importlib

    import main as main_mod

    importlib.reload(main_mod)
    win = main_mod.MainWindow()
    return win


# ---------------------------------------------------------------------------
# apply_language flipping
# ---------------------------------------------------------------------------


def test_apply_english_flips_labels(tmp_path, monkeypatch):
    win = _make_window(tmp_path, monkeypatch)
    from i18n import apply_language

    apply_language(win.ui, "en")
    ui = win.ui
    assert ui.menu.title() == "&File"
    assert ui.menu_2.title() == "&Settings"
    assert ui.menu_3.title() == "&Help"
    assert ui.choose_origin.title() == "Source Coordinate Type"
    assert ui.choose_target.title() == "Target Coordinate Type"
    assert ui.pushButton.text() == "Convert"
    assert ui.label.text() == "Ellipsoid"
    assert ui.GCS_1.text() == "Geodetic"
    assert ui.choose_origin_ECEF.text() == "ECEF (Spatial Rectangular)"


def test_apply_chinese_restores_labels(tmp_path, monkeypatch):
    win = _make_window(tmp_path, monkeypatch)
    from i18n import apply_language

    apply_language(win.ui, "en")
    apply_language(win.ui, "zh")
    ui = win.ui
    assert ui.menu.title() == "文件(F)"
    assert ui.pushButton.text() == "转换坐标"
    assert ui.label.text() == "椭球"
    assert ui.choose_origin.title() == "选择源坐标类型"


def test_combo_items_flip(tmp_path, monkeypatch):
    win = _make_window(tmp_path, monkeypatch)
    from i18n import apply_language

    apply_language(win.ui, "en")
    ui = win.ui
    # GCS_unit_1 item 0 -> "deg:min:sec", item 2 -> "deg"
    assert ui.GCS_unit_1.itemText(0) == "deg:min:sec"
    assert ui.GCS_unit_1.itemText(2) == "deg"
    apply_language(win.ui, "zh")
    assert ui.GCS_unit_1.itemText(0) == "度:分:秒"
    assert ui.GCS_unit_1.itemText(2) == "度"


def test_ellipsoid_combo_english(tmp_path, monkeypatch):
    win = _make_window(tmp_path, monkeypatch)
    from i18n import apply_language

    apply_language(win.ui, "en")
    ui = win.ui
    assert ui.comboBox_3.itemText(0) == "WGS84"
    assert ui.comboBox_3.itemText(2) == "Beijing 54"
    assert ui.comboBox_3.itemText(3) == "National 80"


def test_injected_plane_height_label_translates(tmp_path, monkeypatch):
    """The injected lineEdit_11's sibling label has no objectName; must be matched by text."""
    win = _make_window(tmp_path, monkeypatch)
    from PySide6.QtWidgets import QLabel

    from i18n import apply_language

    apply_language(win.ui, "en")
    labels = win.ui.input_PCS.findChildren(QLabel)
    texts = [lbl.text() for lbl in labels]
    assert "Height h(m):" in texts
    assert "高程 h(m):" not in texts
    apply_language(win.ui, "zh")
    texts = [lbl.text() for lbl in win.ui.input_PCS.findChildren(QLabel)]
    assert "高程 h(m):" in texts
    assert "Height h(m):" not in texts


def test_injected_menu_actions_translate(tmp_path, monkeypatch):
    win = _make_window(tmp_path, monkeypatch)
    from i18n import apply_language

    apply_language(win.ui, "en")
    titles = [a.text() for a in win.ui.menu.actions()]
    assert "Batch CSV Convert…" in titles
    assert "Datum Transform Params…" in titles
    assert "Map Preview…" in titles
    apply_language(win.ui, "zh")
    titles = [a.text() for a in win.ui.menu.actions()]
    assert "批量 CSV 转换…" in titles
    assert "数据变换参数…" in titles
    assert "地图预览…" in titles


def test_custom_crs_combo_item_stable(tmp_path, monkeypatch):
    win = _make_window(tmp_path, monkeypatch)
    from i18n import apply_language

    apply_language(win.ui, "en")
    last = win.ui.comboBox_5.itemText(win.ui.comboBox_5.count() - 1)
    assert last == "Custom CRS"
    apply_language(win.ui, "zh")
    last = win.ui.comboBox_5.itemText(win.ui.comboBox_5.count() - 1)
    assert last == "Custom CRS"


# ---------------------------------------------------------------------------
# persistence
# ---------------------------------------------------------------------------


def test_save_load_pref_round_trip(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from i18n import load_pref, save_pref

    assert not (tmp_path / "language.json").exists()
    save_pref("en")
    assert load_pref() == "en"
    save_pref("zh")
    assert load_pref() == "zh"


def test_load_pref_missing_file_uses_locale(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from i18n import load_pref

    # No file -> falls back to detect_default_language; either zh or en is valid.
    lang = load_pref()
    assert lang in ("zh", "en")


def test_load_pref_corrupt_file_uses_locale(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "language.json").write_text("{ broken", encoding="utf-8")
    from i18n import load_pref

    lang = load_pref()
    assert lang in ("zh", "en")


def test_detect_default_language_locale_prefix(monkeypatch):
    import i18n

    monkeypatch.setattr("locale.getlocale", lambda: ("zh_CN", "cp936"))
    assert i18n.detect_default_language() == "zh"
    monkeypatch.setattr("locale.getlocale", lambda: ("en_US", "cp1252"))
    assert i18n.detect_default_language() == "en"
