# core.py
from pyproj import Transformer


# 定义常用的椭球体参数
ELLIPSOIDS = {
    "WGS84": {"a": 6378137.0, "f": 1 / 298.257223563},
    "CGCS2000": {"a": 6378137.0, "f": 1 / 298.257222101},
    "北京54": {"a": 6378245.0, "f": 1 / 298.3},
    "国家80": {"a": 6378140.0, "f": 1 / 298.257}
}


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

    def convert_dms_to_decimal(self, dms_str: str) -> float:
        """
        将度分秒格式 (DMS) 转换为十进制格式。
        支持以下格式：
        - "39°54'43.39\"N"
        - "39 54 43.39N"
        - "39:54:43.39N"
        :param dms_str: 度分秒格式字符串。
        :return: 转换后的十进制格式。
        """
        try:
            # 去除前后空格
            dms_str = dms_str.strip()

            # 检查方向（N、S、E、W 必须在末尾）
            direction = dms_str[-1].upper()  # 提取最后一个字符作为方向
            if direction not in ['N', 'S', 'E', 'W']:
                raise ValueError("方向必须是 'N', 'S', 'E', 'W' 中的一个")

            # 去掉方向部分，保留 DMS 数值部分
            dms_str = dms_str[:-1].strip()

            # 替换 `:` 为 ` `，使其与其他格式兼容
            dms_str = dms_str.replace(":", " ").replace("°", " ").replace("'", " ").replace('"', " ")

            # 拆分度、分、秒
            parts = dms_str.split()
            if len(parts) != 3:
                raise ValueError("DMS 格式错误: 应为 '度:分:秒' 或 '度 分 秒' 格式")

            # 转换为浮点数
            degrees, minutes, seconds = map(float, parts)

            # 检查分、秒范围
            if not (0 <= minutes < 60):
                raise ValueError("分钟必须在 0 和 60 之间")
            if not (0 <= seconds < 60):
                raise ValueError("秒数必须在 0 和 60 之间")

            # 计算十进制度数
            decimal_degrees = degrees + minutes / 60 + seconds / 3600

            # 根据方向调整正负号
            if direction in ['S', 'W']:
                decimal_degrees = -decimal_degrees

            return decimal_degrees
        except ValueError as e:
            raise ValueError(f"DMS 格式错误: {e}")
        except Exception as e:
            raise ValueError(f"无法解析 DMS 输入: {e}")

    # ----------------- 坐标转换函数 -----------------
    def geodetic_to_ecef(self, lat_deg, lon_deg, h, source_crs):
        """大地坐标 -> 空间直角坐标 (ECEF)"""
        ecef_crs = "EPSG:4978"
        transformer = Transformer.from_crs(source_crs, ecef_crs, always_xy=True)
        X, Y, Z = transformer.transform(lon_deg, lat_deg, h)
        return X, Y, Z

    def ecef_to_geodetic(self, X, Y, Z, source_crs="EPSG:4978"):
        """空间直角坐标 (ECEF) -> 大地坐标"""
        geodetic_crs = "EPSG:4326"
        transformer = Transformer.from_crs(source_crs, geodetic_crs, always_xy=True)
        lon_deg, lat_deg, h = transformer.transform(X, Y, Z)
        return lat_deg, lon_deg, h

    def geodetic_to_gauss_kruger(self, lat_deg, lon_deg, source_crs, zone_width=3):
        """大地坐标 -> 高斯-克吕格平面坐标"""
        central_meridian = (int(lon_deg // zone_width) * zone_width) + zone_width // 2
        gauss_kruger_crs = (
            f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} +k=1 +x_0=500000 +y_0=0 +ellps=WGS84 +units=m +no_defs"
        )
        transformer = Transformer.from_crs(source_crs, gauss_kruger_crs, always_xy=True)
        x, y = transformer.transform(lon_deg, lat_deg)
        return x, y

    def gauss_kruger_to_geodetic(self, x, y, source_crs, zone_width=3):
        """高斯-克吕格平面坐标 -> 大地坐标"""
        zone_number = int(y // 1e6)
        central_meridian = (zone_number - 1) * zone_width + zone_width // 2
        gauss_kruger_crs = (
            f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} +k=1 +x_0=500000 +y_0=0 +ellps=WGS84 +units=m +no_defs"
        )
        transformer = Transformer.from_crs(gauss_kruger_crs, source_crs, always_xy=True)
        lon_deg, lat_deg = transformer.transform(x, y)
        return lat_deg, lon_deg

    def geodetic_to_utm(self, lat_deg, lon_deg, source_crs):
        """大地坐标 -> UTM平面坐标"""
        zone = int((lon_deg + 180) / 6) + 1  # 自动计算 UTM 带号
        utm_crs = f"EPSG:326{zone:02d}" if lat_deg >= 0 else f"EPSG:327{zone:02d}"
        transformer = Transformer.from_crs(source_crs, utm_crs, always_xy=True)
        x, y = transformer.transform(lon_deg, lat_deg)
        return x, y, zone

    def utm_to_geodetic(self, x, y, zone, lat_deg, source_crs="EPSG:4326"):
        """UTM平面坐标 -> 大地坐标"""
        utm_crs = f"EPSG:326{zone:02d}" if lat_deg >= 0 else f"EPSG:327{zone:02d}"
        transformer = Transformer.from_crs(utm_crs, source_crs, always_xy=True)
        lon_deg, lat_deg = transformer.transform(x, y)
        return lat_deg, lon_deg

    def geodetic_to_epsg3857(self, lat_deg, lon_deg):
        """大地坐标 -> EPSG 3857 (Web Mercator)"""
        transformer = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
        x, y = transformer.transform(lon_deg, lat_deg)
        return x, y

    def epsg3857_to_geodetic(self, x, y):
        """EPSG 3857 (Web Mercator) -> 大地坐标"""
        transformer = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
        lon_deg, lat_deg = transformer.transform(x, y)
        return lat_deg, lon_deg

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
