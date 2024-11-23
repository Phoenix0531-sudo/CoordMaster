# signal.py
from PySide6.QtWidgets import QMessageBox, QDialog, QVBoxLayout, QLabel, QComboBox, QPushButton, QLineEdit
from pyproj import Transformer
from core import CoordinateConverterCore

# 投影类型和对应的参数
PROJECTIONS = {
    "Gauss-Krüger Projection 三度带": {"zone_width": 3, "method": "geodetic_to_gauss_kruger"},
    "Gauss-Krüger Projection 六度带": {"zone_width": 6, "method": "geodetic_to_gauss_kruger"},
    "UTM": {"zone_width": 6, "method": "geodetic_to_utm"},
    "EPSG 3857": {"method": "geodetic_to_epsg3857"}
}


class ProjectionDialog(QDialog):
    def __init__(self, current_projection="Gauss-Krüger Projection 三度带", custom_zone_width="", parent=None):
        super(ProjectionDialog, self).__init__(parent)
        self.setWindowTitle("选择地图投影")
        layout = QVBoxLayout()

        self.label = QLabel("选择投影类型:")
        layout.addWidget(self.label)

        self.combo_box = QComboBox()
        self.combo_box.addItems([
            "Gauss-Krüger Projection 三度带",
            "Gauss-Krüger Projection 六度带",
            "UTM",
            "EPSG 3857",
            "自定义"
        ])
        index = self.combo_box.findText(current_projection)
        if index >= 0:
            self.combo_box.setCurrentIndex(index)
        layout.addWidget(self.combo_box)

        self.custom_zone_label = QLabel("自定义投影带宽 (度):")
        layout.addWidget(self.custom_zone_label)
        self.custom_zone_width = QLineEdit()
        self.custom_zone_width.setText(custom_zone_width)
        layout.addWidget(self.custom_zone_width)
        self.custom_zone_width.setEnabled(current_projection == "自定义")

        self.combo_box.currentIndexChanged.connect(self.on_projection_change)

        self.button = QPushButton("确认")
        layout.addWidget(self.button)

        self.setLayout(layout)

        self.button.clicked.connect(self.accept)

    def on_projection_change(self):
        selected_projection = self.combo_box.currentText()
        self.custom_zone_width.setEnabled(selected_projection == "自定义")

    def get_projection(self):
        selected_projection = self.combo_box.currentText()
        if selected_projection == "Gauss-Krüger Projection 三度带":
            return selected_projection, "3"
        elif selected_projection == "Gauss-Krüger Projection 六度带":
            return selected_projection, "6"
        elif selected_projection == "自定义":
            return selected_projection, self.custom_zone_width.text()
        else:
            return selected_projection, ""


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

    def get_crs_definition(self, ellipsoid, projection=None, additional_params=None):
        """
        根据用户选择的椭球和投影动态生成 PROJ CRS 定义。
        """
        ellipsoid_to_proj = {
            "WGS84": "+datum=WGS84",
            "CGCS2000": "+datum=CGCS2000",
            "北京54": "+a=6378245 +rf=298.3",
            "国家80": "+a=6378140 +rf=298.257"
        }

        if ellipsoid not in ellipsoid_to_proj:
            raise ValueError(f"未知的椭球名称: {ellipsoid}")

        ellipsoid_proj = ellipsoid_to_proj[ellipsoid]

        # 动态生成 CRS 定义
        if projection is None or projection == "geographic":
            return f"+proj=longlat {ellipsoid_proj} +no_defs"
        elif projection == "ecef":
            return f"+proj=geocent {ellipsoid_proj} +units=m +no_defs"
        elif projection == "utm":
            zone = additional_params.get("zone", 50)
            northern = additional_params.get("northern", True)
            hemisphere_flag = "+north" if northern else "+south"
            return f"+proj=utm +zone={zone} {hemisphere_flag} {ellipsoid_proj} +units=m +no_defs"
        elif projection == "gauss-kruger":
            central_meridian = additional_params.get("central_meridian", 105)
            return (f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} +k=1 {ellipsoid_proj} +x_0=500000 +y_0=0 +units=m "
                    f"+no_defs")
        else:
            raise ValueError(f"未知的投影方式: {projection}")

    def perform_conversion(self):
        try:
            # 获取用户选择的椭球和投影
            ellipsoid_text = self.ui.comboBox_3.currentText()
            projection_params = {
                "projection": self.selected_projection,
                "zone_width": self.custom_zone_width,
            }

            # 获取源和目标 CRS 定义
            source_crs = self.get_crs_definition(ellipsoid_text)
            target_crs_ecef = self.get_crs_definition(ellipsoid_text, "ecef")

            # 根据输入页面状态执行不同的转换
            if self.ui.stackedWidget_1.currentIndex() == 0:  # 空间直角坐标 -> 大地坐标 / 平面坐标
                x = float(self.ui.lineEdit.text())
                y = float(self.ui.lineEdit_4.text())
                z = float(self.ui.lineEdit_5.text())

                if self.ui.stackedWidget_2.currentIndex() == 1:  # 转换为大地坐标
                    lat, lon, h = self.converter.ecef_to_geodetic(x, y, z, source_crs=target_crs_ecef)
                    self.display_geodetic(lat, lon, h)

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 转换为平面坐标
                    x_proj, y_proj = self.converter.geodetic_to_gauss_kruger(x, y, source_crs, projection_params)
                    self.ui.lineEdit_18.setText(f"{x_proj:.4f}")
                    self.ui.lineEdit_19.setText(f"{y_proj:.4f}")

            elif self.ui.stackedWidget_1.currentIndex() == 1:  # 大地坐标 -> 空间直角坐标 / 平面坐标
                lat_str = self.ui.lineEdit_6.text()
                lon_str = self.ui.lineEdit_7.text()
                h = float(self.ui.lineEdit_8.text())

                # 将 DMS 转换为十进制度
                lat = self.converter.convert_dms_to_decimal(lat_str)
                lon = self.converter.convert_dms_to_decimal(lon_str)

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 转换为空间直角坐标
                    x, y, z = self.converter.geodetic_to_ecef(lat, lon, h, source_crs)
                    self.display_ecef(x, y, z)

                elif self.ui.stackedWidget_2.currentIndex() == 2:  # 转换为平面坐标
                    x_proj, y_proj = self.converter.geodetic_to_gauss_kruger(lat, lon, source_crs, projection_params)
                    self.ui.lineEdit_18.setText(f"{x_proj:.4f}")
                    self.ui.lineEdit_19.setText(f"{y_proj:.4f}")

            elif self.ui.stackedWidget_1.currentIndex() == 2:  # 平面坐标 -> 空间直角坐标 / 大地坐标
                x = float(self.ui.lineEdit_9.text())
                y = float(self.ui.lineEdit_10.text())
                h = float(self.ui.lineEdit_11.text())

                if self.ui.stackedWidget_2.currentIndex() == 0:  # 转换为空间直角坐标
                    x_ecef, y_ecef, z_ecef = self.converter.gauss_kruger_to_geodetic(x, y, source_crs, projection_params)
                    self.display_ecef(x_ecef, y_ecef, z_ecef)

                elif self.ui.stackedWidget_2.currentIndex() == 1:  # 转换为大地坐标
                    lat, lon = self.converter.gauss_kruger_to_geodetic(x, y, source_crs, projection_params)
                    self.display_geodetic(lat, lon, h)

        except Exception as e:
            QMessageBox.critical(None, "转换错误", f"错误: {str(e)}")

    def display_geodetic(self, lat, lon, h):
        lat_dms = self.converter.convert_decimal_to_dms(lat, 'lat')
        lon_dms = self.converter.convert_decimal_to_dms(lon, 'lon')
        self.ui.lineEdit_15.setText(lat_dms)
        self.ui.lineEdit_16.setText(lon_dms)
        self.ui.lineEdit_17.setText(f"{h:.6f}")

    def display_ecef(self, x, y, z):
        self.ui.lineEdit_12.setText(f"{x:.4f}")
        self.ui.lineEdit_13.setText(f"{y:.4f}")
        self.ui.lineEdit_14.setText(f"{z:.4f}")
