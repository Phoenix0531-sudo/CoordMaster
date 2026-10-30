"""Help center structure, navigation, and localization regression checks."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QPushButton

from main import MainWindow


def test_help_footer_theme_and_about_action(monkeypatch):
    app = QApplication.instance() or QApplication([])
    hints = app.styleHints()
    original_scheme = hints.colorScheme()
    original_style = app.styleSheet()
    original_font = app.font()
    if app.platformName() == 'offscreen':
        # Qt's offscreen plugin reports Unknown even after setColorScheme.
        # Simulate that platform hint while exercising MainWindow's real path.
        class ColorSchemeHints:
            scheme = original_scheme
            colorSchemeChanged = hints.colorSchemeChanged

            def setColorScheme(self, scheme):
                self.scheme = scheme

            def colorScheme(self):
                return self.scheme

        simulated_hints = ColorSchemeHints()
        monkeypatch.setattr(QApplication, 'styleHints', staticmethod(lambda: simulated_hints))
    window = MainWindow()
    called = []
    monkeypatch.setattr(QMessageBox, 'about', lambda *args: called.append(args))
    try:
        window.show()
        window._about()
        dialog = window._help_dialog
        about = dialog.findChild(QPushButton, 'helpAboutButton')
        close = dialog.findChild(QPushButton, 'helpCloseButton')
        assert about is not None and close is not None
        for theme, surface in ((1, '#ffffff'), (2, '#1f2227')):
            window._apply_theme(theme)
            app.processEvents()
            style = dialog.styleSheet()
            assert f'background: {surface}' in style
            for state in ('', ':hover', ':focus'):
                assert f'QPushButton#helpAboutButton{state}' in style
                assert f'QPushButton#helpCloseButton{state}' in style
            assert 'min-height: 33px' in style and 'border: 1px solid' in style
        dialog.navigation.setCurrentRow(3)
        assert dialog.pages.currentIndex() == 3
        about.click()
        assert len(called) == 1 and called[0][1] == 'CoordMaster'
        assert dialog.isVisible()
        close.click()
        assert not dialog.isVisible()
    finally:
        window.close()
        hints.setColorScheme(original_scheme)
        app.setStyleSheet(original_style)
        app.setFont(original_font)
        app.processEvents()


def test_help_is_non_modal_reusable_and_navigable():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.show()
        window.ui.helpNavigation.click()
        app.processEvents()

        dialog = window._help_dialog
        assert dialog is not None
        assert dialog.isVisible()
        assert not dialog.isModal()
        assert dialog.navigation.count() == 5
        assert dialog.pages.count() == 5
        assert dialog.navigation.item(3).text() == '手动七参数'
        assert dialog.navigation.currentRow() == 0
        assert dialog.pages.currentIndex() == 0

        dialog.navigation.setCurrentRow(2)
        assert dialog.pages.currentIndex() == 2
        page_text = [label.text() for label in dialog.pages.currentWidget().findChildren(QLabel)]
        assert "坐标参考系统与基准参数" in page_text
        assert any("Helmert" in content for content in page_text)

        window._about()
        assert window._help_dialog is dialog
        assert dialog.navigation.currentRow() == 2
        dialog.close()
        window.activateWindow()
        app.processEvents()
        QTest.keyClick(window, Qt.Key_F1)
        app.processEvents()
        assert dialog.isVisible()
    finally:
        window.close()


def test_help_reopens_in_current_language():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.show()
        window._about()
        previous = window._help_dialog
        previous.navigation.setCurrentRow(1)
        window.signals._current_lang = "en"
        window._about()

        dialog = window._help_dialog
        assert dialog is not previous
        assert not previous.isVisible()
        app.processEvents()
        assert dialog.isVisible()
        assert dialog.language == "en"
        assert dialog.navigation.item(1).text() == "Batch CSV"
        assert dialog.pages.currentIndex() == 1
        assert dialog.windowTitle() == "CoordMaster · Help"
    finally:
        window.close()


def test_help_search_filters_topics_and_supports_ctrl_f():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window.show()
        window._about()
        dialog = window._help_dialog
        app.processEvents()

        QTest.keyClick(dialog, Qt.Key_F, Qt.ControlModifier)
        app.processEvents()
        assert dialog.search_box.hasFocus()

        dialog.search_box.setText("Helmert")
        app.processEvents()
        assert dialog.navigation.currentRow() == 2
        assert dialog.pages.currentIndex() == 2
        assert dialog.navigation.item(0).isHidden()
        assert not dialog.navigation.item(2).isHidden()
        assert dialog.pages.isVisible()

        dialog.search_box.setText("nonexistent help topic")
        app.processEvents()
        assert dialog.empty_result.isVisible()
        assert not dialog.pages.isVisible()

        dialog.search_box.clear()
        app.processEvents()
        assert not dialog.empty_result.isVisible()
        assert dialog.pages.isVisible()
        assert all(not dialog.navigation.item(row).isHidden() for row in range(dialog.navigation.count()))
    finally:
        window.close()
