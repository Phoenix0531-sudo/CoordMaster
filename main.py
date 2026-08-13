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
        self.signals = SignalHandler(self.ui)  # 将信号处理器与UI连接


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
