# signal.py
from PySide6.QtWidgets import QMessageBox, QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton, QLineEdit
from core import CoordinateConverterCore

# 投影类型和对应的参数
PROJECTIONS = {
    "Gauss-Krüger Projection 三度带": {"zone_width": 3, "method": "geodetic_to_gauss_kruger"},
    "Gauss-Krüger Projection 六度带": {"zone_width": 6, "method": "geodetic_to_gauss_kruger"},
    "UTM": {"zone_width": 6, "method": "geodetic_to_utm"},
    "EPSG 3857": {"method": "geodetic_to_epsg3857"}
}


class SignalHandler:
    def __init__(self, ui):
        self.ui = ui
        self.converter = CoordinateConverterCore()
        self.selected_projection = "Gauss-Krüger Projection 三度带"
        self.custom_zone_width = ""  # 初始化自定义投影带宽

        # 连接信号到槽函数
        self.ui.choose_origin_ECEF.clicked.connect(self.on_choose_origin_ECEF_clicked)
        self.ui.GCS_1.clicked.connect(self.on_GCS_1_clicked)
        self.ui.choose_origin_PCS.clicked.connect(self.on_choose_origin_PCS_clicked)
        self.ui.choose_target_ECEF.clicked.connect(self.on_choose_target_ECEF_clicked)
        self.ui.GCS_2.clicked.connect(self.on_GCS_2_clicked)
        self.ui.choose_target_PCS.clicked.connect(self.on_choose_target_PCS_clicked)
        self.ui.pushButton.clicked.connect(self.perform_conversion)

        # 连接信号
        self.ui.map_projection.triggered.connect(self.show_projection_dialog)
        self.ui.pushButton.clicked.connect(self.perform_conversion)

    def show_projection_dialog(self):
        dialog = ProjectionDialog(self.selected_projection, self.custom_zone_width)
        if dialog.exec_() == QDialog.Accepted:
            self.selected_projection, self.custom_zone_width = dialog.get_projection()
            if not self.custom_zone_width:  # 如果自定义带宽为空，设置为默认值
                self.custom_zone_width = "3"
        print(f"当前选择的投影: {self.selected_projection}")
        if self.selected_projection == "自定义":
            print(f"自定义投影带宽: {self.custom_zone_width} 度")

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

    def get_proj_string_from_ellipsoid(self,ellipsoid):
        """
        根据用户选择的椭球名称获取对应的 PROJ 可识别的坐标系参数。
        """
        # 映射表: 椭球名称 -> PROJ 参数
        ellipsoid_to_proj = {
            "WGS84": "EPSG:4326",  # WGS84 坐标系 (全球标准)
            "CGCS2000": "EPSG:4490",  # 中国 2000 国家大地坐标系
            "北京54": "+proj=longlat +a=6378245 +rf=298.3 +no_defs",  # 北京54 坐标系
            "国家80": "+proj=longlat +a=6378140 +rf=298.257 +no_defs"  # 西安80 坐标系
        }

        # 检查输入的 ellipsoid 是否在映射表中
        if ellipsoid not in ellipsoid_to_proj:
            raise ValueError(f"未知的椭球名称: {ellipsoid}")

        # 返回对应的 PROJ 参数
        return ellipsoid_to_proj[ellipsoid]

    def perform_conversion(self):
        try:
            ellipsoid_text = self.ui.comboBox_3.currentText()
            original_ellipsoid = self.get_proj_string_from_ellipsoid(ellipsoid_text)
            projection = self.selected_projection

            if self.ui.stackedWidget_1.currentIndex() == 0:  # 空间直角坐标 -> 大地坐标 / 平面坐标
                x = float(self.ui.lineEdit.text())
                y = float(self.ui.lineEdit_4.text())
                z = float(self.ui.lineEdit_5.text())

                if self.ui.stackedWidget_2.currentIndex() == 1:  # 大地坐标
                    lat, lon, h = self.converter.ecef_to_geodetic(x, y, z, original_ellipsoid)
                    lat_dms = self.converter.convert_decimal_to_dms(lat, 'lat')
                    lon_dms = self.converter.convert_decimal_to_dms(lon, 'lon')
                    self.ui.lineEdit_15.setText(lat_dms)
                    self.ui.lineEdit_16.setText(lon_dms)
                    self.ui.lineEdit_17.setText(f"{h:.6f}")

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 平面坐标
                    self.handle_projection_conversion(x, y, z, original_ellipsoid, projection, self.custom_zone_width)

            elif self.ui.stackedWidget_1.currentIndex() == 1:  # 大地坐标 -> 空间直角坐标 / 平面坐标
                lat_str = self.ui.lineEdit_6.text()
                lon_str = self.ui.lineEdit_7.text()
                h = float(self.ui.lineEdit_8.text())

                lat = self.converter.convert_dms_to_decimal(lat_str)
                lon = self.converter.convert_dms_to_decimal(lon_str)

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 空间直角坐标
                    x, y, z = self.converter.geodetic_to_ecef(lat, lon, h, original_ellipsoid)
                    self.ui.lineEdit_12.setText(f"{x:.4f}")
                    self.ui.lineEdit_13.setText(f"{y:.4f}")
                    self.ui.lineEdit_14.setText(f"{z:.4f}")

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 平面坐标
                    self.handle_projection_conversion(lat, lon, h, original_ellipsoid, projection, self.custom_zone_width)


            elif self.ui.stackedWidget_1.currentIndex() == 2:  # 平面坐标 -> 空间直角坐标 / 大地坐标

                x = float(self.ui.lineEdit_9.text())

                y = float(self.ui.lineEdit_10.text())

                h = float(self.ui.lineEdit_11.text())

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 空间直角坐标

                    x_ecef, y_ecef, z_ecef = self.converter.gauss_kruger_to_ecef(x, y, h, original_ellipsoid)

                    self.ui.lineEdit_12.setText(f"{x_ecef:.4f}")

                    self.ui.lineEdit_13.setText(f"{y_ecef:.4f}")

                    self.ui.lineEdit_14.setText(f"{z_ecef:.4f}")


                elif self.ui.stackedWidget_2.currentIndex() == 1:  # 大地坐标

                    if projection == "UTM":

                        # 确保 lon 已经被赋值，或者在转换过程中计算得到

                        zone = int((x + 180) / 6) + 1  # 确保带号是基于实际坐标进行计算

                        lat, lon = self.converter.utm_to_geodetic(x, y, zone, original_ellipsoid)

                    elif projection == "EPSG 3857":

                        lat, lon = self.converter.epsg3857_to_geodetic(x, y)

                    else:

                        lat, lon = self.converter.gauss_kruger_to_geodetic(x, y, original_ellipsoid)

                    lat_dms = self.converter.convert_decimal_to_dms(lat, 'lat')

                    lon_dms = self.converter.convert_decimal_to_dms(lon, 'lon')

                    self.ui.lineEdit_15.setText(lat_dms)

                    self.ui.lineEdit_16.setText(lon_dms)

                    self.ui.lineEdit_17.setText(f"{h:.6f}")


        except ValueError as e:
            QMessageBox.critical(None, "转换错误", str(e))

    def handle_projection_conversion(self, x, y, z, ellipsoid, projection, custom_zone_width):
        projection_config = PROJECTIONS.get(projection)
        method_name = projection_config["method"]

        # 根据用户选择的投影类型设置投影带宽
        if projection == "自定义" and custom_zone_width:
            zone_width = float(custom_zone_width)  # 使用自定义带宽
            x_proj, y_proj = self.converter.geodetic_to_gauss_kruger(x, y, ellipsoid, zone_width=zone_width)
            self.ui.lineEdit_20.setText("N/A")  # 自定义投影时忽略高度
        elif method_name == "geodetic_to_gauss_kruger":
            zone_width = projection_config.get("zone_width", 3)  # 默认是三度带
            x_proj, y_proj = self.converter.geodetic_to_gauss_kruger(x, y, ellipsoid, zone_width=zone_width)
            self.ui.lineEdit_20.setText(f"{z:.4f}")  # 正常显示高度
        elif method_name == "geodetic_to_epsg3857":
            x_proj, y_proj = self.converter.geodetic_to_epsg3857(x, y)
            self.ui.lineEdit_20.setText("N/A")  # EPSG 3857 忽略高度
        elif method_name == "geodetic_to_utm":
            x_proj, y_proj = self.converter.geodetic_to_utm(x, y, ellipsoid)
            self.ui.lineEdit_20.setText("N/A")  # UTM 忽略高度
        else:
            x_proj, y_proj = getattr(self.converter, method_name)(x, y)
            self.ui.lineEdit_20.setText(f"{z:.4f}")  # 正常显示高度

        # 显示 X 和 Y 坐标
        self.ui.lineEdit_18.setText(f"{x_proj:.4f}")
        self.ui.lineEdit_19.setText(f"{y_proj:.4f}")


class ProjectionDialog(QDialog):
    def __init__(self, current_projection="Gauss-Krüger Projection 三度带", custom_zone_width="", parent=None):
        super(ProjectionDialog, self).__init__(parent)
        self.setWindowTitle("选择地图投影")
        layout = QVBoxLayout()

        self.label = QLabel("选择投影类型:")
        layout.addWidget(self.label)

        # 投影选择下拉框
        self.combo_box = QComboBox()
        self.combo_box.addItems([
            "Gauss-Krüger Projection 三度带",
            "Gauss-Krüger Projection 六度带",
            "UTM",
            "EPSG 3857",
            "自定义"
        ])
        # 设置默认选择为当前选择的投影
        index = self.combo_box.findText(current_projection)
        if index >= 0:
            self.combo_box.setCurrentIndex(index)
        layout.addWidget(self.combo_box)

        # 自定义投影带宽输入框
        self.custom_zone_label = QLabel("自定义投影带宽 (度):")
        layout.addWidget(self.custom_zone_label)
        self.custom_zone_width = QLineEdit()
        self.custom_zone_width.setText(custom_zone_width)  # 设置当前的自定义带宽
        layout.addWidget(self.custom_zone_width)

        # 禁用或启用自定义投影带宽输入框，默认禁用除非用户选择 "自定义"
        self.custom_zone_width.setEnabled(current_projection == "自定义")

        # 连接投影选择框的变化事件
        self.combo_box.currentIndexChanged.connect(self.on_projection_change)

        self.button = QPushButton("确认")
        layout.addWidget(self.button)

        self.setLayout(layout)

        # 连接按钮点击事件
        self.button.clicked.connect(self.accept)

    def on_projection_change(self):
        """根据选择的投影类型启用或禁用自定义带宽输入框。"""
        selected_projection = self.combo_box.currentText()
        if selected_projection == "自定义":
            self.custom_zone_width.setEnabled(True)  # 启用自定义带宽输入框
        else:
            self.custom_zone_width.setEnabled(False)  # 禁用自定义带宽输入框

    def get_projection(self):
        """根据选择的投影类型返回投影方式和投影带宽。"""
        selected_projection = self.combo_box.currentText()

        # 设置带宽，三度带为3，六度带为6，自定义为用户输入的值
        if selected_projection == "Gauss-Krüger Projection 三度带":
            return selected_projection, "3"
        elif selected_projection == "Gauss-Krüger Projection 六度带":
            return selected_projection, "6"
        elif selected_projection == "自定义":
            return selected_projection, self.custom_zone_width.text()  # 返回用户输入的带宽
        else:
            return selected_projection, ""  # 其他投影不需要带宽

