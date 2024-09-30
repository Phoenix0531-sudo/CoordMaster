# core.py
import math

ELLIPSOIDS = {
    "WGS84": {"a": 6378137.0, "f": 1 / 298.257223563},
    "北京54": {"a": 6378245.0, "f": 1 / 298.3},
    "西安80": {"a": 6378140.0, "f": 1 / 298.257},
}

class CoordinateConverterCore:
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

        # 初始纬度估计
        lat = math.atan2(Z + ep2 * b * math.sin(theta) ** 3, p - e2 * a * math.cos(theta) ** 3)

        N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        h = p / math.cos(lat) - N

        # 迭代改进纬度和高度
        for _ in range(5):
            N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
            h_new = p / math.cos(lat) - N
            lat = math.atan2(Z + e2 * N * math.sin(lat), p)
            h = h_new

        lat_deg = math.degrees(lat)
        lon_deg = math.degrees(lon)

        return lat_deg, lon_deg, h

    def geodetic_to_gauss_kruger(self, lat_deg, lon_deg, ellipsoid_name):
        ellipsoid = ELLIPSOIDS[ellipsoid_name]
        a = ellipsoid["a"]
        f = ellipsoid["f"]
        e2 = 2 * f - f ** 2

        lat_rad = math.radians(lat_deg)
        lon_rad = math.radians(lon_deg)

        zone_width = 6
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

    def gauss_kruger_to_geodetic(self, x, y, ellipsoid_name):
        ellipsoid = ELLIPSOIDS[ellipsoid_name]
        a = ellipsoid["a"]
        f = ellipsoid["f"]
        e2 = 2 * f - f ** 2
        ee = e2 / (1 - e2)

        zone_width = 6
        zone_number = int(y / 1e6)
        y = y - zone_number * 1e6 - 500000

        lon0_deg = zone_number * zone_width - zone_width / 2
        lon0_rad = math.radians(lon0_deg)

        M = x
        mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))

        e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))

        J1 = 3 * e1 / 2 - 27 * e1 ** 3 / 32
        J2 = 21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32
        J3 = 151 * e1 ** 3 / 96
        J4 = 1097 * e1 ** 4 / 512

        fp = mu + J1 * math.sin(2 * mu) + J2 * math.sin(4 * mu) + J3 * math.sin(6 * mu) + J4 * math.sin(8 * mu)

        C1 = ee * math.cos(fp) ** 2
        T1 = math.tan(fp) ** 2
        N1 = a / math.sqrt(1 - e2 * math.sin(fp) ** 2)
        R1 = a * (1 - e2) / (1 - e2 * math.sin(fp) ** 2) ** 1.5
        D = y / N1

        lat = fp - (N1 * math.tan(fp) / R1) * (D ** 2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ee) * D ** 4 / 24 +
                                               (61 + 90 * T1 + 298 * C1 + 45 * T1 ** 2 - 252 * ee - 3 * C1 ** 2) * D ** 6 / 720)

        lon = lon0_rad + (D - (1 + 2 * T1 + C1) * D ** 3 / 6 +
                          (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ee + 24 * T1 ** 2) * D ** 5 / 120) / math.cos(fp)

        lat_deg = math.degrees(lat)
        lon_deg = math.degrees(lon)

        return lat_deg, lon_deg

    def ecef_to_gauss_kruger(self, X, Y, Z, ellipsoid_name):
        # Step 1: ECEF to Geodetic
        lat_deg, lon_deg, h = self.ecef_to_geodetic(X, Y, Z, ellipsoid_name)
        # Step 2: Geodetic to Gauss-Kruger
        x, y = self.geodetic_to_gauss_kruger(lat_deg, lon_deg, ellipsoid_name)
        return x, y

    def gauss_kruger_to_ecef(self, x, y, h, ellipsoid_name):
        # Step 1: Gauss-Kruger to Geodetic
        lat_deg, lon_deg = self.gauss_kruger_to_geodetic(x, y, ellipsoid_name)
        # Step 2: Geodetic to ECEF
        X, Y, Z = self.geodetic_to_ecef(lat_deg, lon_deg, h, ellipsoid_name)
        return X, Y, Z

    def convert_dms_to_decimal(self, dms_str):
        """
        将度分秒(DMS)格式转换为十进制格式
        """
        try:
            parts = dms_str.split(':')
            if len(parts) != 3:
                raise ValueError("DMS格式无效")

            degrees = float(parts[0])
            minutes = float(parts[1])
            seconds = float(parts[2][:-1])
            direction = parts[2][-1]

            decimal = degrees + minutes / 60 + seconds / 3600

            if direction in ['S', 'W']:
                decimal = -decimal

            return decimal
        except ValueError:
            raise ValueError(f"Invalid DMS format: {dms_str}")

    def convert_decimal_to_dms(self, decimal, coord_type):
        """
        将十进制格式转换为度分秒(DMS)格式，并保留秒的精度到小数点后6位。
        """
        is_negative = decimal < 0
        decimal = abs(decimal)
        degrees = int(decimal)
        minutes = int((decimal - degrees) * 60)
        seconds = (decimal - degrees - minutes / 60) * 3600

        # 防止秒的最后一位四舍五入
        seconds_str = f"{seconds:.7f}"[:-1]

        direction = ''
        if coord_type == 'lat':
            direction = 'S' if is_negative else 'N'
        elif coord_type == 'lon':
            direction = 'W' if is_negative else 'E'

        return f"{degrees:02d}:{minutes:02d}:{seconds_str}{direction}"

