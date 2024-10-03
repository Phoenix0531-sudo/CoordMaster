# core.py
import math
from PySide6.QtWidgets import QMessageBox

# 定义常用的椭球体参数
ELLIPSOIDS = {
    "WGS84": {"a": 6378137.0, "f": 1 / 298.257223563},  # WGS84 椭球体参数
    "CGCS2000": {"a": 6378137.0, "f": 1 / 298.257222101},  # CGCS2000 椭球体参数
    "北京54": {"a": 6378245.0, "f": 1 / 298.3},  # 北京54 椭球体参数
    "西安80": {"a": 6378140.0, "f": 1 / 298.257},  # 西安80 椭球体参数
}


class CoordinateConverterCore:
    def __init__(self):
        self.R = 6378137  # 固定的地球半径（用于 EPSG 3857）

    def convert_decimal_to_dms(self, decimal_degrees, coord_type):
        """
        将十进制度转换为度分秒格式。
        输入参数：
        decimal_degrees: 十进制度数（例如 39.9123）
        coord_type: 'lat' 或 'lon'，表示纬度或经度

        返回值：
        度分秒格式的字符串，例如：39°54'43.39"N 或 116°23'50.87"E
        """
        try:
            # 处理纬度的正负号
            if coord_type == 'lat':
                direction = 'N' if decimal_degrees >= 0 else 'S'
            elif coord_type == 'lon':
                direction = 'E' if decimal_degrees >= 0 else 'W'
            else:
                raise ValueError("coord_type必须是'lat'或'lon'")

            # 取绝对值
            decimal_degrees = abs(decimal_degrees)

            # 计算度、分、秒
            degrees = int(decimal_degrees)
            minutes = int((decimal_degrees - degrees) * 60)
            seconds = (decimal_degrees - degrees - minutes / 60) * 3600

            # 格式化为度分秒字符串
            dms_str = f"{degrees}:{minutes}:{seconds:.2f}{direction}"

            return dms_str
        except Exception as e:
            raise ValueError(f"无法转换为DMS格式: {str(e)}")

    def convert_dms_to_decimal(self, dms_str):
        """
        将度分秒格式转换为十进制格式。
        输入参数：
        dms_str: 字符串，例如 "39:54:43.39N" 或 "116:23:50.87E"

        返回值：
        十进制度数
        """
        try:
            # 根据符号识别南北纬或东西经
            direction = dms_str[-1]
            if direction not in ['N', 'S', 'E', 'W']:
                raise ValueError("无效的方向字符，必须是 'N', 'S', 'E' 或 'W'")

            # 移除最后的方向字符，并根据不同的分隔符处理
            dms_str = dms_str[:-1].strip()

            # 尝试根据 ":" 分割度、分、秒
            if ":" in dms_str:
                parts = dms_str.split(":")
            else:
                parts = dms_str.replace('°', ' ').replace("'", ' ').replace('"', ' ').split()

            # 提取度、分、秒
            degrees = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2])

            # 计算十进制度数
            decimal_degrees = degrees + (minutes / 60) + (seconds / 3600)

            # 如果是南纬或西经，结果需要取负
            if direction == 'S' or direction == 'W':
                decimal_degrees = -decimal_degrees

            return decimal_degrees
        except Exception as e:
            raise ValueError(f"无效的DMS格式: {dms_str} - 错误: {str(e)}")

    # 大地坐标转换为空间直角坐标
    def geodetic_to_ecef(self, lat_deg, lon_deg, h, ellipsoid_name):
        ellipsoid = ELLIPSOIDS[ellipsoid_name]
        a = ellipsoid["a"]
        f = ellipsoid["f"]
        e2 = 2 * f - f ** 2

        lat_rad = math.radians(lat_deg)
        lon_rad = math.radians(lon_deg)

        N = a / math.sqrt(1 - e2 * math.sin(lat_rad) ** 2)

        X = (N + h) * math.cos(lat_rad) * math.cos(lon_rad)
        Y = (N + h) * math.cos(lat_rad) * math.sin(lon_rad)
        Z = (N * (1 - e2) + h) * math.sin(lat_rad)

        return X, Y, Z

    # 空间直角坐标转换为大地坐标
    def ecef_to_geodetic(self, X, Y, Z, ellipsoid_name):
        ellipsoid = ELLIPSOIDS[ellipsoid_name]
        a = ellipsoid["a"]
        f = ellipsoid["f"]
        e2 = 2 * f - f ** 2

        b = a * (1 - f)
        ep2 = (a ** 2 - b ** 2) / b ** 2

        p = math.sqrt(X ** 2 + Y ** 2)
        theta = math.atan2(Z * a, p * b)

        lon = math.atan2(Y, X)

        lat = math.atan2(Z + ep2 * b * math.sin(theta) ** 3, p - e2 * a * math.cos(theta) ** 3)

        N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        h = p / math.cos(lat) - N

        for _ in range(5):
            N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
            h_new = p / math.cos(lat) - N
            lat = math.atan2(Z + e2 * N * math.sin(lat), p)
            h = h_new

        lat_deg = math.degrees(lat)
        lon_deg = math.degrees(lon)

        return lat_deg, lon_deg, h

    def gauss_kruger_to_geodetic(self, x, y, ellipsoid_name, zone_width=3):
        """
        将高斯-克吕格投影的平面坐标转换为大地坐标（纬度、经度）
        x: 高斯-克吕格坐标的 x 值
        y: 高斯-克吕格坐标的 y 值
        ellipsoid_name: 椭球体的名称，例如 'WGS84'
        zone_width: 投影带宽，默认为 3 度带
        """
        ellipsoid = ELLIPSOIDS[ellipsoid_name]
        a = ellipsoid["a"]
        f = ellipsoid["f"]
        e2 = 2 * f - f ** 2

        zone_number = int(y / 1e6)  # 假设 y 中的带号信息
        lon0_deg = zone_number * zone_width - zone_width / 2 - 180
        lon0_rad = math.radians(lon0_deg)

        y -= 500000  # 去掉虚拟带平移

        y -= zone_number * 1e6

        M = x
        mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))

        e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))

        J1 = 3 * e1 / 2 - 27 * e1 ** 3 / 32
        J2 = 21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32
        J3 = 151 * e1 ** 3 / 96
        J4 = 1097 * e1 ** 4 / 512

        fp = mu + J1 * math.sin(2 * mu) + J2 * math.sin(4 * mu) + J3 * math.sin(6 * mu) + J4 * math.sin(8 * mu)

        C1 = e2 / (1 - e2) * math.cos(fp) ** 2
        T1 = math.tan(fp) ** 2
        N1 = a / math.sqrt(1 - e2 * math.sin(fp) ** 2)
        R1 = a * (1 - e2) / (1 - e2 * math.sin(fp) ** 2) ** 1.5
        D = y / N1

        # 计算纬度
        lat_rad = fp - (N1 * math.tan(fp) / R1) * (
                    D ** 2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * e2) * D ** 4 / 24 +
                    (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * e2 - 3 * C1 ** 2) * D ** 6 / 720)
        lat_deg = math.degrees(lat_rad)

        # 计算经度
        lon_rad = lon0_rad + (D - (1 + 2 * T1 + C1) * D ** 3 / 6 +
                              (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * e2 + 24 * T1 ** 2) * D ** 5 / 120) / math.cos(
            fp)
        lon_deg = math.degrees(lon_rad)

        return lat_deg, lon_deg

    # 大地坐标转换为高斯-克吕格平面坐标
    def geodetic_to_gauss_kruger(self, lat_deg, lon_deg, ellipsoid_name, zone_width=6):
        ellipsoid = ELLIPSOIDS[ellipsoid_name]
        a = ellipsoid["a"]
        f = ellipsoid["f"]
        e2 = 2 * f - f ** 2

        lat_rad = math.radians(lat_deg)
        lon_rad = math.radians(lon_deg)

        zone_number = int((lon_deg + 180) / zone_width) + 1
        lon0_deg = zone_number * zone_width - zone_width / 2 - 180
        lon0_rad = math.radians(lon0_deg)

        l = lon_rad - lon0_rad

        N = a / math.sqrt(1 - e2 * math.sin(lat_rad) ** 2)
        t = math.tan(lat_rad)
        eta2 = e2 / (1 - e2) * math.cos(lat_rad) ** 2

        A0 = 1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256
        A2 = 3 / 8 * (e2 + e2 ** 2 / 4 + 15 * e2 ** 3 / 128)
        A4 = 15 / 256 * (e2 ** 2 + 3 * e2 ** 3 / 4)
        A6 = 35 * e2 ** 3 / 3072

        m = a * (A0 * lat_rad - A2 * math.sin(2 * lat_rad) + A4 * math.sin(4 * lat_rad) - A6 * math.sin(6 * lat_rad))

        x = m + N * t * (l ** 2 / 2 + (5 - t ** 2 + 9 * eta2 + 4 * eta2 ** 2) * l ** 4 / 24 +
                         (61 - 58 * t ** 2 + t ** 4 + 270 * eta2 - 330 * t ** 2 * eta2) * l ** 6 / 720)
        y = N * (l + (1 - t ** 2 + eta2) * l ** 3 / 6 +
                 (5 - 18 * t ** 2 + t ** 4 + 14 * eta2 - 58 * t ** 2 * eta2) * l ** 5 / 120)

        y = y + 500000
        if zone_width == 6:
            y += zone_number * 1e6

        return x, y

    # 大地坐标转换为UTM平面坐标
    def geodetic_to_utm(self, lat_deg, lon_deg, ellipsoid_name):
        return self.geodetic_to_gauss_kruger(lat_deg, lon_deg, ellipsoid_name, zone_width=6)

    # 大地坐标转换为EPSG 3857坐标（Web Mercator）
    def geodetic_to_epsg3857(self, lat_deg, lon_deg):
        x = self.R * math.radians(lon_deg)
        y = self.R * math.log(math.tan((math.pi / 4) + math.radians(lat_deg) / 2))
        return x, y  # 不包含高度 h

    def epsg3857_to_geodetic(self, x, y):
        lon_deg = math.degrees(x / self.R)
        lat_deg = math.degrees(2 * math.atan(math.exp(y / self.R)) - math.pi / 2)
        return lat_deg, lon_deg

    def utm_to_geodetic(self, x, y, zone, ellipsoid_name):
        return self.gauss_kruger_to_geodetic(x, y, ellipsoid_name, zone_width=6)
