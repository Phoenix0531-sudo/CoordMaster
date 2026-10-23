"""Regression checks for readable navigation and the fixed action footer."""
from PySide6.QtWidgets import QApplication, QBoxLayout


def test_header_and_badge_remain_readable():
    from main import MainWindow

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    for language in ('zh', 'en'):
        window.signals._current_lang = language
        window.manual_operation = {'direction': 'forward'}
        window._apply_product_language()
        for width in (480, 600, 720, 1100, 600):
            window.resize(width, 900)
            app.processEvents()
            title = window.ui.workspaceTitle
            badge = window.manual_status
            assert title.width() >= title.fontMetrics().horizontalAdvance(title.text())
            assert badge.width() >= badge.fontMetrics().horizontalAdvance(badge.text())
            assert not badge.wordWrap()
            assert window.ui.navigationRow.direction() == (
                QBoxLayout.TopToBottom if width <= 720 else QBoxLayout.LeftToRight)
            for name in ('batchNavigation', 'mapNavigation', 'settingsNavigation', 'helpNavigation'):
                button = getattr(window.ui, name)
                point = button.mapTo(window, button.rect().topLeft())
                assert point.x() >= 0
                assert point.x() + button.width() <= window.width()
    window.resize(1920, 1040)
    app.processEvents()
    content = window.ui.centralwidget
    assert content.width() <= 1360
    container = window.workspace_scroll.widget()
    assert abs(content.x() * 2 + content.width() - container.width()) <= 2
    assert window.action_footer.width() > content.width()
    for width in (624, 960):
        window.resize(width, 861)
        app.processEvents()
        assert window.workspace_scroll.horizontalScrollBar().maximum() == 0
    window.close()
