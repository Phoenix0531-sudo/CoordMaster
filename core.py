# core.py
import pyproj
from pyproj import Transformer


class CoordinateConverterCore:
    def __init__(self):
        self.R = 6378137  # 固定地球半径（用于 EPSG:3857）

    # ----------------- 工具函数 -----------------
    def convert_decimal_to_dms(self, decimal_degrees: float, coord_type: str) -> str:
        """
        将十进制度数转换为度分秒格式 (DMS)。

        支持以下增强：
        1. 处理浮点误差导致的秒溢出问题。
        2. 验证输入合法性。
        3. 提供标准的 DMS 格式输出，如 "39°54'43.39\"N"。

        :param decimal_degrees: 十进制的度数。
        :param coord_type: 坐标类型 ('lat' 表示纬度, 'lon' 表示经度)。
        :return: 度分秒格式的字符串 (如 "39°54'43.39\"N")。
        """
        try:
            # 检查坐标类型是否合法
            if coord_type not in ('lat', 'lon'):
                raise ValueError("coord_type 必须是 'lat' 或 'lon'")

            # 设置方向（纬度 'N/S'，经度 'E/W'）
            direction = {'lat': ('N', 'S'), 'lon': ('E', 'W')}[coord_type]
            is_positive = decimal_degrees >= 0
            decimal_degrees = abs(decimal_degrees)

            # 计算度、分、秒
            degrees = int(decimal_degrees)
            minutes = int((decimal_degrees - degrees) * 60)
            seconds = (decimal_degrees - degrees - minutes / 60) * 3600

            # 修正浮点误差导致的溢出问题
            seconds = round(seconds, 2)
            if seconds >= 60.0:  # 秒溢出到下一分钟
                seconds -= 60.0
                minutes += 1
            if minutes >= 60:  # 分钟溢出到下一度
                minutes -= 60
                degrees += 1

            # 确定方向符号
            dir_symbol = direction[0] if is_positive else direction[1]

            # 返回格式化的 DMS 字符串
            return f"{degrees}°{minutes}'{seconds:.2f}\"{dir_symbol}"

        except Exception as e:
            raise ValueError(f"无法将十进制度数转换为 DMS 格式: {e}")

    def convert_dms_to_decimal(self, dms_str):
        """
        将 DMS（度:分:秒）格式的字符串 (如 "39:54:43.39N") 转换为十进制。
        :param dms_str: DMS 字符串 (如 "39:54:43.39N" 或 "116:23:50.87E")。
        :return: 十进制的度数 (float)。
        """
        try:
            # 检查方向 (最后一位)
            direction = dms_str[-1]
            if direction not in ['N', 'S', 'E', 'W']:
                raise ValueError("DMS 格式错误: 缺少方向 (如 'N', 'S', 'E', 'W')")

            # 去掉方向字符并分割度:分:秒
            dms_str = dms_str[:-1].strip()  # 移除最后的方向字符
            parts = dms_str.split(":")
            if len(parts) != 3:
                raise ValueError("DMS 格式错误: 应为 '度:分:秒' 格式，例如 39:54:43.39N")

            # 转换为浮点数
            degrees = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2])

            # 转换为十进制格式
            decimal_degrees = degrees + minutes / 60 + seconds / 3600

            # 根据方向调整符号
            if direction in ['S', 'W']:  # 南纬或西经为负
                decimal_degrees = -decimal_degrees
            return decimal_degrees
        except Exception as e:
            raise ValueError(f"DMS 转换错误: {e}")

    # ----------------- 坐标转换函数 -----------------
    def geodetic_to_ecef(self, lat_deg, lon_deg, h, source_crs, target_crs):
        """大地坐标 -> 空间直角坐标 (ECEF)"""
        # 获取投影坐标系
        geodetic_crs = pyproj.CRS(source_crs)
        ecef_crs = pyproj.CRS(target_crs)

        # 创建转换器对象
        transformer = pyproj.Transformer.from_crs(geodetic_crs, ecef_crs, always_xy=True)

        # 执行转换
        x, y, z = transformer.transform(lon_deg, lat_deg, h)  # 目标为ECEF坐标系
        return x, y, z

    def ecef_to_geodetic(self, X, Y, Z, source_crs, target_crs):
        """空间直角坐标 (ECEF) -> 大地坐标"""
        # 获取ECEF坐标系和大地坐标系
        ecef_crs = pyproj.CRS(source_crs)
        geodetic_crs = pyproj.CRS(target_crs)

        # 创建转换器对象
        transformer = pyproj.Transformer.from_crs(ecef_crs, geodetic_crs, always_xy=True)

        # 执行转换
        lon, lat, h = transformer.transform(X, Y, Z)  # 转换为经纬度和高程
        return lat, lon, h

    def geodetic_to_plane(self, lat_deg, lon_deg, source_crs, target_crs):
        """大地坐标 -> 平面坐标"""
        # 获取大地坐标系和平面坐标系
        geodetic_crs = pyproj.CRS(source_crs)
        plane_crs = pyproj.CRS(target_crs)

        # 创建转换器对象
        transformer = pyproj.Transformer.from_crs(geodetic_crs, plane_crs, always_xy=True)

        # 执行转换
        x_proj, y_proj = transformer.transform(lon_deg, lat_deg)  # 转换为平面坐标
        return x_proj, y_proj

    def plane_to_geodetic(self, x, y, source_crs, target_crs):
        """平面坐标 -> 大地坐标"""
        # 获取平面坐标系和大地坐标系
        plane_crs = pyproj.CRS(source_crs)
        geodetic_crs = pyproj.CRS(target_crs)

        # 创建转换器对象
        transformer = pyproj.Transformer.from_crs(plane_crs, geodetic_crs, always_xy=True)

        # 执行转换
        lon, lat = transformer.transform(x, y)  # 转换为经纬度
        return lat, lon

    def ecef_to_plane(self, x, y, z, source_crs, target_crs):
        """空间直角坐标 (ECEF) -> 平面坐标"""
        # 获取获取ECEF坐标系和平面坐标系
        ecef_crs = pyproj.CRS(source_crs)
        plane_crs = pyproj.CRS(target_crs)

        # 创建转换器对象
        transformer = pyproj.Transformer.from_crs(ecef_crs, plane_crs, always_xy=True)

        # 执行转换
        x_proj, y_proj = transformer.transform(x, y)  # 转换为平面坐标
        return x_proj, y_proj

    def plane_to_ecef(self, x, y, z, source_crs, target_crs):
        """平面坐标 -> 空间直角坐标 (ECEF)"""
        # 获取获取ECEF坐标系和平面坐标系
        plane_crs = pyproj.CRS(source_crs)
        ecef_crs = pyproj.CRS(target_crs)

        # 创建转换器对象
        transformer = pyproj.Transformer.from_crs(plane_crs, ecef_crs, always_xy=True)

        # 执行转换：使用传入的 z（平面坐标无高程时调用方传 0）
        x, y, z = transformer.transform(x, y, z)  # 转换为ECEF坐标
        return x, y, z

    # ----------------- 通用转换函数 -----------------
    def transform_coordinates(self, x, y, z=None, source_crs="EPSG:4326", target_crs="EPSG:3857"):
        """
        通用坐标转换函数，支持三维和二维
        """
        transformer = Transformer.from_crs(source_crs, target_crs, always_xy=True)
        if z is not None:
            x_out, y_out, z_out = transformer.transform(x, y, z)
            return x_out, y_out, z_out
        else:
            x_out, y_out = transformer.transform(x, y)
            return x_out, y_out
