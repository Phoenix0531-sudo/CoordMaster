# signal.py
from PySide6.QtWidgets import QMessageBox
from core import CoordinateConverterCore


class SignalHandler:
    def __init__(self, ui):
        self.ui = ui
        self.converter = CoordinateConverterCore()

        # 连接信号到槽函数
        self.ui.choose_origin_ECEF.clicked.connect(self.on_choose_origin_ECEF_clicked)
        self.ui.GCS_1.clicked.connect(self.on_GCS_1_clicked)
        self.ui.choose_origin_PCS.clicked.connect(self.on_choose_origin_PCS_clicked)
        self.ui.choose_target_ECEF.clicked.connect(self.on_choose_target_ECEF_clicked)
        self.ui.GCS_2.clicked.connect(self.on_GCS_2_clicked)
        self.ui.choose_target_PCS.clicked.connect(self.on_choose_target_PCS_clicked)
        self.ui.pushButton.clicked.connect(self.perform_conversion)

    def on_choose_origin_ECEF_clicked(self):
        self.ui.stackedWidget_1.setCurrentIndex(0)  # 切换到“空间直角坐标”页面

    def on_GCS_1_clicked(self):
        self.ui.stackedWidget_1.setCurrentIndex(1)  # 切换到“地理坐标”页面

    def on_choose_origin_PCS_clicked(self):
        self.ui.stackedWidget_1.setCurrentIndex(2)  # 切换到“平面坐标”页面

    def on_choose_target_ECEF_clicked(self):
        self.ui.stackedWidget_2.setCurrentIndex(0)  # 切换到“空间直角坐标”页面

    def on_GCS_2_clicked(self):
        self.ui.stackedWidget_2.setCurrentIndex(1)  # 切换到“地理坐标”页面

    def on_choose_target_PCS_clicked(self):
        self.ui.stackedWidget_2.setCurrentIndex(2)  # 切换到“平面坐标”页面

    def perform_conversion(self):
        try:
            # 获取当前选择的椭球体
            ellipsoid = self.ui.comboBox_3.currentText()

            if self.ui.stackedWidget_1.currentIndex() == 0:  # 空间直角坐标 -> 大地坐标 / 平面坐标
                x = float(self.ui.lineEdit.text())  # X
                y = float(self.ui.lineEdit_4.text())  # Y
                z = float(self.ui.lineEdit_5.text())  # Z

                if self.ui.stackedWidget_2.currentIndex() == 1:  # 大地坐标
                    lat, lon, h = self.converter.ecef_to_geodetic(x, y, z, ellipsoid)
                    lat_dms = self.converter.convert_decimal_to_dms(lat, 'lat')
                    lon_dms = self.converter.convert_decimal_to_dms(lon, 'lon')
                    self.ui.lineEdit_15.setText(lat_dms)
                    self.ui.lineEdit_16.setText(lon_dms)
                    self.ui.lineEdit_17.setText(f"{h:.6f}")

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 平面坐标
                    x_gk, y_gk = self.converter.ecef_to_gauss_kruger(x, y, z, ellipsoid)
                    self.ui.lineEdit_18.setText(f"{x_gk:.4f}")
                    self.ui.lineEdit_19.setText(f"{y_gk:.4f}")
                    self.ui.lineEdit_20.setText(f"{z:.4f}")

            elif self.ui.stackedWidget_1.currentIndex() == 1:  # 大地坐标 -> 空间直角坐标 / 平面坐标
                lat_str = self.ui.lineEdit_6.text()  # 纬度
                lon_str = self.ui.lineEdit_7.text()  # 经度
                h = float(self.ui.lineEdit_8.text())  # 高度

                lat = self.converter.convert_dms_to_decimal(lat_str)
                lon = self.converter.convert_dms_to_decimal(lon_str)

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 空间直角坐标
                    x, y, z = self.converter.geodetic_to_ecef(lat, lon, h, ellipsoid)
                    self.ui.lineEdit_12.setText(f"{x:.4f}")
                    self.ui.lineEdit_13.setText(f"{y:.4f}")
                    self.ui.lineEdit_14.setText(f"{z:.4f}")

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 平面坐标
                    x_gk, y_gk = self.converter.geodetic_to_gauss_kruger(lat, lon, ellipsoid)
                    self.ui.lineEdit_18.setText(f"{x_gk:.4f}")
                    self.ui.lineEdit_19.setText(f"{y_gk:.4f}")
                    self.ui.lineEdit_20.setText(f"{h:.4f}")

            elif self.ui.stackedWidget_1.currentIndex() == 2:  # 平面坐标 -> 空间直角坐标 / 大地坐标
                x = float(self.ui.lineEdit_9.text())  # X
                y = float(self.ui.lineEdit_10.text())  # Y
                h = float(self.ui.lineEdit_11.text())  # 高度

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

            else:
                raise ValueError("未知的坐标转换类型")

        except ValueError as e:
            QMessageBox.critical(None, "转换错误", str(e))
