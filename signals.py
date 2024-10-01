# signal.py
from PySide6.QtWidgets import QMessageBox, QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton
from core import CoordinateConverterCore

# 投影类型和对应的参数
PROJECTIONS = {
    "GK 三度带": {"zone_width": 3, "method": "geodetic_to_gauss_kruger"},
    "GK 六度带": {"zone_width": 6, "method": "geodetic_to_gauss_kruger"},
    "UTM": {"zone_width": 6, "method": "geodetic_to_utm"},
    "EPSG 3857": {"method": "geodetic_to_epsg3857"}
}

class SignalHandler:
    def __init__(self, ui):
        self.ui = ui
        self.converter = CoordinateConverterCore()
        self.selected_projection = "GK 六度带"

        # 连接信号
        self.ui.map_projection.triggered.connect(self.show_projection_dialog)
        self.ui.pushButton.clicked.connect(self.perform_conversion)

    def show_projection_dialog(self):
        dialog = ProjectionDialog()
        if dialog.exec_() == QDialog.Accepted:
            self.selected_projection = dialog.get_projection()

    def perform_conversion(self):
        try:
            ellipsoid = self.ui.comboBox_3.currentText()
            projection = self.selected_projection

            if self.ui.stackedWidget_1.currentIndex() == 0:  # 空间直角坐标 -> 大地坐标 / 平面坐标
                x = float(self.ui.lineEdit.text())
                y = float(self.ui.lineEdit_4.text())
                z = float(self.ui.lineEdit_5.text())

                if self.ui.stackedWidget_2.currentIndex() == 1:  # 大地坐标
                    lat, lon, h = self.converter.ecef_to_geodetic(x, y, z, ellipsoid)
                    lat_dms = self.converter.convert_decimal_to_dms(lat, 'lat')
                    lon_dms = self.converter.convert_decimal_to_dms(lon, 'lon')
                    self.ui.lineEdit_15.setText(lat_dms)
                    self.ui.lineEdit_16.setText(lon_dms)
                    self.ui.lineEdit_17.setText(f"{h:.6f}")

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 平面坐标
                    self.handle_projection_conversion(x, y, z, ellipsoid, projection)

            elif self.ui.stackedWidget_1.currentIndex() == 1:  # 大地坐标 -> 空间直角坐标 / 平面坐标
                lat_str = self.ui.lineEdit_6.text()
                lon_str = self.ui.lineEdit_7.text()
                h = float(self.ui.lineEdit_8.text())

                lat = self.converter.convert_dms_to_decimal(lat_str)
                lon = self.converter.convert_dms_to_decimal(lon_str)

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 空间直角坐标
                    x, y, z = self.converter.geodetic_to_ecef(lat, lon, h, ellipsoid)
                    self.ui.lineEdit_12.setText(f"{x:.4f}")
                    self.ui.lineEdit_13.setText(f"{y:.4f}")
                    self.ui.lineEdit_14.setText(f"{z:.4f}")

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 平面坐标
                    self.handle_projection_conversion(lat, lon, h, ellipsoid, projection)

            elif self.ui.stackedWidget_1.currentIndex() == 2:  # 平面坐标 -> 空间直角坐标 / 大地坐标
                x = float(self.ui.lineEdit_9.text())
                y = float(self.ui.lineEdit_10.text())
                h = float(self.ui.lineEdit_11.text())

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 空间直角坐标
                    x_ecef, y_ecef, z_ecef = self.converter.gauss_kruger_to_ecef(x, y, h, ellipsoid)
                    self.ui.lineEdit_12.setText(f"{x_ecef:.4f}")
                    self.ui.lineEdit_13.setText(f"{y_ecef:.4f}")
                    self.ui.lineEdit_14.setText(f"{z_ecef:.4f}")

                elif self.ui.stackedWidget_2.currentIndex() == 1:  # 大地坐标
                    lat, lon = self.converter.gauss_kruger_to_geodetic(x, y, ellipsoid)
                    lat_dms = self.converter.convert_decimal_to_dms(lat, 'lat')
                    lon_dms = self.converter.convert_decimal_to_dms(lon, 'lon')
                    self.ui.lineEdit_15.setText(lat_dms)
                    self.ui.lineEdit_16.setText(lon_dms)
                    self.ui.lineEdit_17.setText(f"{h:.6f}")

        except ValueError as e:
            QMessageBox.critical(None, "转换错误", str(e))

    def handle_projection_conversion(self, x, y, z, ellipsoid, projection):
        projection_config = PROJECTIONS.get(projection)
        method_name = projection_config["method"]

        if method_name == "geodetic_to_gauss_kruger":
            zone_width = projection_config.get("zone_width", 6)
            x_proj, y_proj = getattr(self.converter, method_name)(x, y, ellipsoid, zone_width)
        else:
            x_proj, y_proj = getattr(self.converter, method_name)(x, y)

        self.ui.lineEdit_18.setText(f"{x_proj:.4f}")
        self.ui.lineEdit_19.setText(f"{y_proj:.4f}")
        self.ui.lineEdit_20.setText(f"{z:.4f}")


class ProjectionDialog(QDialog):
    def __init__(self, parent=None):
        super(ProjectionDialog, self).__init__(parent)
        self.setWindowTitle("选择地图投影")

        layout = QVBoxLayout()
        self.label = QLabel("选择投影类型:")
        layout.addWidget(self.label)

        # 设置对话框大小
        self.resize(150, 50)

        self.combo_box = QComboBox()
        self.combo_box.addItems(PROJECTIONS.keys())
        layout.addWidget(self.combo_box)

        self.button = QPushButton("确认")
        layout.addWidget(self.button)
        self.setLayout(layout)

        self.button.clicked.connect(self.accept)

    def get_projection(self):
        return self.combo_box.currentText()
