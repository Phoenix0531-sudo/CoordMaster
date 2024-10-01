# core.py
import math
from PySide6.QtWidgets import QMessageBox

# 定义常用的椭球体参数
ELLIPSOIDS = {
    "WGS84": {"a": 6378137.0, "f": 1 / 298.257223563},  # WGS84 椭球体参数
    "CGCS2000": {"a": 6378137.0, "f": 1 / 298.257222101},   # CGCS2000 椭球体参数
    "北京54": {"a": 6378245.0, "f": 1 / 298.3},  # 北京54 椭球体参数
    "西安80": {"a": 6378140.0, "f": 1 / 298.257},  # 西安80 椭球体参数
}

class CoordinateConverterCore:
    def __init__(self):
        self.R = 6378137  # 固定的地球半径（用于 EPSG 3857）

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

        return x, y
