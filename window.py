# window.py
# 主窗口定义，负责连接 UI 和信号槽
from PySide6.QtWidgets import QMainWindow
from ui import Ui_COORD  # 导入 UI 类
from signals import SignalHandler  # 导入信号槽管理器


class MainWindow(QMainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.ui = Ui_COORD()
        self.ui.setupUi(self)
        self.signal_manager = SignalHandler(self.ui)  # 创建信号槽管理器并绑定 UI
