# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
# core.py
from functools import lru_cache
from math import isfinite

import pyproj


@lru_cache(maxsize=128)
def _transformer(source_crs, target_crs):
    """Bounded cache: reuse expensive PROJ pipelines across CSV rows."""
    return pyproj.Transformer.from_crs(source_crs, target_crs, always_xy=True)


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
            if coord_type not in ("lat", "lon"):
                raise ValueError("coord_type 必须是 'lat' 或 'lon'")

            # 设置方向（纬度 'N/S'，经度 'E/W'）
            direction = {"lat": ("N", "S"), "lon": ("E", "W")}[coord_type]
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
            if direction not in ["N", "S", "E", "W"]:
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
            if direction in ["S", "W"]:  # 南纬或西经为负
                decimal_degrees = -decimal_degrees
            return decimal_degrees
        except Exception as e:
            raise ValueError(f"DMS 转换错误: {e}")

    def parse_angle(self, text, coord_type):
        """Accept decimal degrees or explicit degree:minute:second hemisphere input."""
        text = text.strip().upper()
        if ":" in text:
            if not text.endswith(tuple("NS" if coord_type == "lat" else "EW")):
                raise ValueError("经纬度方向与输入字段不匹配")
            parts = text[:-1].split(":")
            if len(parts) != 3:
                raise ValueError("度分秒格式应为 度:分:秒N/S/E/W")
            degrees, minutes, seconds = map(float, parts)
            if degrees < 0 or not 0 <= minutes < 60 or not 0 <= seconds < 60:
                raise ValueError("度分秒数值无效")
            value = self.convert_dms_to_decimal(text)
        else:
            value = float(text)
        limit = 90 if coord_type == "lat" else 180
        if not isfinite(value) or abs(value) > limit:
            raise ValueError(f"坐标范围应为 {-limit} 到 {limit} 度")
        return value

    # ----------------- 坐标转换函数 -----------------
    def _transform(self, source_crs, target_crs, *coordinates):
        if not all(isfinite(value) for value in coordinates):
            raise ValueError("坐标必须是有限数值")
        try:
            transformer = _transformer(source_crs, target_crs)
            result = transformer.transform(*coordinates, errcheck=True)
            try:
                operation = transformer.get_last_used_operation()
            except pyproj.exceptions.ProjError:
                operation = transformer
            self.last_operation = {
                "description": operation.description,
                "accuracy_metres": operation.accuracy if operation.accuracy >= 0 else None,
                "area": operation.area_of_use.name if operation.area_of_use else None,
                "ballpark": (any(step.has_ballpark_transformation for step in operation.operations)
                             if operation.operations else None),
            }
        except pyproj.exceptions.ProjError as exc:
            raise ValueError(f"坐标转换失败: {exc}") from exc
        if not all(isfinite(value) for value in result):
            raise ValueError("转换结果不是有限数值")
        return result

    def geodetic_to_ecef(self, lat_deg, lon_deg, h, source_crs, target_crs):
        """大地坐标 -> ECEF；公共接口纬度在前，PROJ 经度在前。"""
        return self._transform(source_crs, target_crs, lon_deg, lat_deg, h)

    def ecef_to_geodetic(self, X, Y, Z, source_crs, target_crs):
        lon, lat, h = self._transform(source_crs, target_crs, X, Y, Z)
        return lat, lon, h

    def geodetic_to_plane(self, lat_deg, lon_deg, source_crs, target_crs):
        return self._transform(source_crs, target_crs, lon_deg, lat_deg)

    def plane_to_geodetic(self, x, y, source_crs, target_crs):
        lon, lat = self._transform(source_crs, target_crs, x, y)
        return lat, lon

    def ecef_to_plane(self, x, y, z, source_crs, target_crs):
        xp, yp, _ = self._transform(source_crs, target_crs, x, y, z)
        return xp, yp

    def plane_to_ecef(self, x, y, z, source_crs, target_crs):
        return self._transform(source_crs, target_crs, x, y, z)

    def operation_info(self, source_crs, target_crs):
        """Offline operation candidates, not a surveying accuracy certificate.

        Candidate metadata is intentionally distinct from the operation actually
        used for an individual point (which can vary with location).
        """
        from pyproj.transformer import TransformerGroup

        group = TransformerGroup(source_crs, target_crs, always_xy=True)
        return {
            "best_available": group.best_available,
            "candidates": [
                {
                    "description": operation.description,
                    "accuracy_metres": operation.accuracy if operation.accuracy >= 0 else None,
                    "area": operation.area_of_use.name if operation.area_of_use else None,
                    "ballpark": any(step.has_ballpark_transformation for step in operation.operations),
                }
                for operation in group.transformers
            ],
            "missing_grids": sorted({
                grid.short_name
                for operation in group.unavailable_operations
                for grid in operation.grids if not grid.available
            }),
        }

    def convert_crs(self, x, y, z, source_crs, target_crs, *, manual=None):
        """CRS-first API: longitude/easting first, latitude/northing second.

        None means absent height, never an implicit zero. A supplied height on
        a 2D CRS is carried through; it is not a vertical datum conversion.
        Legacy convert_point retains latitude-first and its output shapes.
        """
        try:
            source = pyproj.CRS.from_user_input(source_crs)
            target = pyproj.CRS.from_user_input(target_crs)
        except pyproj.exceptions.CRSError as exc:
            raise ValueError(str(exc)) from exc
        for crs in (source, target):
            if not (crs.is_geographic or crs.is_projected or crs.is_geocentric) or crs.is_compound:
                raise ValueError("Only geographic, projected and geocentric CRS are supported")
        if z is None and (source.is_geocentric or target.is_geocentric
                          or len(source.axis_info) == 3 or len(target.axis_info) == 3):
            raise ValueError("An explicit height / third coordinate is required for this 3D conversion")
        if any(crs.is_geographic and any(axis.unit_name != "degree" for axis in crs.axis_info[:2])
               for crs in (source, target)):
            raise ValueError("Geographic CRS with non-degree angular units are not yet supported")
        if source.is_geographic and (abs(x) > 180 or abs(y) > 90):
            raise ValueError("Longitude / latitude outside valid degree range")
        if manual is not None:
            return self._manual_transform(x, y, z, source, target, manual)
        # Promote horizontal CRS only when a genuine 3D operation needs height.
        if z is not None and (source.is_geocentric or target.is_geocentric
                              or len(source.axis_info) == 3 or len(target.axis_info) == 3):
            source, target = source.to_3d(), target.to_3d()
        coordinates = (x, y) if z is None else (x, y, z)
        return self._transform(source, target, *coordinates)

    def _manual_transform(self, x, y, z, source, target, manual):
        """Explicit local WGS84-frame adjustment; never an inferred datum relation.

        Restrict adapters to the WGS84 datum so their only job is coordinate
        representation conversion. Bound/dynamic/other datums are not supported.
        PROJ performs both the Cartesian Helmert and representation conversions.
        """
        if z is None:
            raise ValueError("Manual Helmert requires explicit ellipsoidal height / Z")
        if not all(isfinite(v) for v in (x, y, z)):
            raise ValueError("Coordinates must be finite")
        wgs = pyproj.CRS(4978).datum
        for crs in (source, target):
            if crs.is_bound or crs.datum != wgs:
                raise ValueError("Manual Helmert currently supports only unbound WGS84 CRS")
        try:
            values = [float(manual[key]) for key in ('dx', 'dy', 'dz', 'rx', 'ry', 'rz', 's')]
            convention = manual['convention']
            direction = manual['direction']
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Invalid manual Helmert specification") from exc
        if not all(isfinite(v) for v in values) or values[-1] <= -1000000:
            raise ValueError("Helmert parameters must be finite with positive scale factor")
        if convention not in ('position_vector', 'coordinate_frame'):
            raise ValueError("Unknown Helmert rotation convention")
        if direction not in ('forward', 'inverse'):
            raise ValueError("Unknown Helmert direction")
        step = ' '.join(f'+{key}={value:.17g}' for key, value in
                        zip(('x', 'y', 'z', 'rx', 'ry', 'rz', 's'), values))
        pipeline = f'+proj=pipeline +step +proj=helmert {step} +convention={convention} +exact'
        try:
            cartesian = _transformer(source.to_3d(), pyproj.CRS(4978)).transform(x, y, z, errcheck=True)
            shifted = pyproj.Transformer.from_pipeline(pipeline).transform(
                *cartesian, direction=direction.upper(), errcheck=True)
            result = _transformer(pyproj.CRS(4978), target.to_3d()).transform(*shifted, errcheck=True)
        except pyproj.exceptions.ProjError as exc:
            raise ValueError(str(exc)) from exc
        if not all(isfinite(v) for v in result):
            raise ValueError("Manual operation produced non-finite coordinates")
        self.last_operation = {
            'description': f'User-specified Helmert / 用户指定七参数 · {direction} · {convention}',
            'accuracy_metres': None, 'ballpark': False, 'area': None,
            'pipeline': pipeline, 'direction': direction,
        }
        return result

    # ----------------- 批量 / 统一调度 -----------------
    def convert_point(self, x, y, z, src_kind, tgt_kind, source_crs, target_crs):
        """按 (src_kind, tgt_kind) 调度到底层 6 个原子转换方法。

        纯数学路径 —— 不做 DMS 解析（那是 UI 特性），不读写任何 lineEdit，
        不依赖 stackedWidget 状态。调用方负责把输入解析为十进制数。

        语义约束（与 perform_conversion 一致）：
          src_kind == 'ecef' *(x,y,z) → 3D 空间直角坐标
          src_kind == 'geodetic' *(lat, lon, h — 十进制度数)
          src_kind == 'plane' *(x, y, z=h 高程补充)

        返回元组长度与 tgt_kind 自然几何维度一致：
          'ecef' -> (X, Y, Z)
          'geodetic' -> (lat, lon, h)
          'plane' -> (x, y)  2D （平面无高程意义）

        同类转换由实际 CRS 决定；相同 CRS 为等价转换。
        新的 CRS-first 调用方使用 convert_crs，以保留可选高度。
        """
        if src_kind == tgt_kind:
            if src_kind not in ("geodetic", "ecef", "plane"):
                raise ValueError(f"未知坐标 kind: {src_kind}")
            coordinates = (y, x, z) if src_kind == "geodetic" else (x, y, z)
            result = self.convert_crs(*coordinates, source_crs, target_crs)
            if tgt_kind == "geodetic":
                return result[1], result[0], *result[2:]
            return result[:2] if tgt_kind == "plane" else result

        if src_kind == "ecef" and tgt_kind == "geodetic":
            return self.ecef_to_geodetic(x, y, z, source_crs, target_crs)  # (lat, lon, h)
        if src_kind == "ecef" and tgt_kind == "plane":
            return self.ecef_to_plane(x, y, z, source_crs, target_crs)  # (xp, yp)
        if src_kind == "geodetic" and tgt_kind == "ecef":
            return self.geodetic_to_ecef(x, y, z, source_crs, target_crs)  # (X, Y, Z)
        if src_kind == "geodetic" and tgt_kind == "plane":
            return self.geodetic_to_plane(x, y, source_crs, target_crs)  # (xp, yp)，z=h 弁弃
        if src_kind == "plane" and tgt_kind == "ecef":
            return self.plane_to_ecef(x, y, z, source_crs, target_crs)  # (X, Y, Z)
        if src_kind == "plane" and tgt_kind == "geodetic":
            return self.plane_to_geodetic(x, y, source_crs, target_crs)  # (lat, lon)，z 未用

        raise ValueError(f"未知坐标 kind 路径: {src_kind} -> {tgt_kind}")


# ======================================================================
# Pure CRS-string builders (module level)
# ----------------------------------------------------------------------
# 这些函数以前是 SignalHandler 方法，与 PySide6 绑定。v0.2.0 CLI 需要零 GUI
# 依赖地复用同一套 CRS 逻辑，所以把它们抽到 core.py 模块级为纯函数，
# SignalHandler 的同名方法变成薄委托（传 self.datum_transforms）。单一真源，
# 避免 GUI 与 CLI 出现两份不一致的 CRS 构建逻辑。
# ======================================================================

# Phase 3 (v0.2.0+): per-ellipsoid 7-param Helmert (+towgs84) defaults。
# Format string: "dx,dy,dz,rx,ry,rz,s" (metres / arc-seconds / ppm, PROJ convention)。
# All zeros = identity-to-WGS84 (保留旧隐式行为：Beijing54 / Xian80 以前拿不到
# +towgs84，pyproj 把到 0,0,0,0,0,0,0 看作相同)。
DEFAULT_DATUM_TRANSFORMS = {
    "WGS84": "0,0,0,0,0,0,0",
    "CGCS2000": "0,0,0,0,0,0,0",
    "北京54": "0,0,0,0,0,0,0",
    "国家80": "0,0,0,0,0,0,0",
}

# Ellipsoid geometry constants (semi-major a, reciprocal flattening 1/f) used by
# the uniform '+a=... +rf=... +towgs84=...' ellipsoid fragment。单个真源。
ELLIPSOID_GEOM = {
    "WGS84": "+a=6378137 +rf=298.257223563",
    "CGCS2000": "+a=6378137 +rf=298.257222101",
    "北京54": "+a=6378245 +rf=298.3",
    "国家80": "+a=6378140 +rf=298.257",
}

# ProjectionDialog 的投影类型长名 → 主面板 combo 用的短名。
LONG_TO_SHORT_PROJECTION = {
    "Gauss-Krüger Projection 3": "Gauss-Krüger-3",
    "Gauss-Krüger Projection 6": "Gauss-Krüger-6",
}

# stackedWidget 页索引 → 坐标类型 kind。fail-fast：不会用 .get() 默认“plane”
# 默默兜底（那正是 P0 #5 静默错）。新加页必须显式在此登记。
KIND_BY_STACK_INDEX = {0: "ecef", 1: "geodetic", 2: "plane"}

# 哨兵：调用方未传 datum_transforms 时用 DEFAULT_DATUM_TRANSFORMS。
# 不能用 None 默认参数（会在 WGS84 datum 判定里与“合法 None 值”歧义）。
_DEFAULT_DATUM = object()


def normalize_projection_params_keys(params_dict):
    """把 ProjectionDialog.get_projection() 返回的长名键转成短名键。

    不在映射里的键（UTM / EPSG 3857 / Custom CRS）原名保留：长短名一致。
    返回新 dict，不修改输入。
    """
    return {LONG_TO_SHORT_PROJECTION.get(k, k): v for k, v in params_dict.items()}


def kind_for_stack_index(idx):
    """页索引 → kind。未知索引 raise ValueError，fail-fast 不默 getline。"""
    try:
        return KIND_BY_STACK_INDEX[int(idx)]
    except (KeyError, ValueError, TypeError) as exc:
        raise ValueError(
            f"未知 stackedWidget 页索引 {idx!r}；请同步更新 core.KIND_BY_STACK_INDEX。"
            f" 当前已注册: {sorted(KIND_BY_STACK_INDEX)}"
        ) from exc


def ellipsoid_proj_string(ellipsoid, datum_transforms=_DEFAULT_DATUM):
    """返回椭球 PROJ 片段，如 '+a=6378245 +rf=298.3 +towgs84=0,0,0,0,0,0,0'。

    Single source for every ellipsoid。WGS84 默认值走 '+datum=WGS84' 短式（保留
    pyproj 的 WGS84 hub 识别）：验证表明用显式 '+a=.../rf=.../+towgs84=0' 写
    出的 WGS84 目标，会让源 CRS 的非零 +towgs84 helmert 静默不执行——跨 datum
    位移塌陷为 0。这是因为 PROJ 利用 '+datum=WGS84' 标识来识别「这是真 WGS84
    hub, 源 helmert 可路由到我」。用户设非默认值 Wgs84 时则回退为显式形式。
    """
    if ellipsoid not in ELLIPSOID_GEOM:
        raise ValueError(f"未知的椭球名称: {ellipsoid}")
    datum = DEFAULT_DATUM_TRANSFORMS if datum_transforms is _DEFAULT_DATUM else datum_transforms
    towgs84 = datum.get(ellipsoid, "0,0,0,0,0,0,0")
    if ellipsoid == "WGS84" and towgs84 == DEFAULT_DATUM_TRANSFORMS["WGS84"]:
        return "+datum=WGS84"
    return f"{ELLIPSOID_GEOM[ellipsoid]} +towgs84={towgs84}"


def crs_for_kind(ellipsoid, kind, projection=None, params=None, datum_transforms=_DEFAULT_DATUM):
    """根据 kind 生成完整 PROJ CRS 字符串。

    kind: 'geodetic' | 'ecef' | 'plane'
      geodetic: +proj=longlat ...
      ecef:     +proj=geocent ...
      plane:    走 crs_definition(ellipsoid, projection, params)

    这是 P0 #5 的核心修复：源/目标必须用与各自坐标类型一致的 CRS，不能用平面
    CRS 填 geodetic/ecef 槽位（会让 Transformer 看到源==目标后做恒等映射）。
    """
    ellipsoid_proj = ellipsoid_proj_string(ellipsoid, datum_transforms)
    if kind == "geodetic":
        return f"+proj=longlat {ellipsoid_proj} +vunits=m +no_defs"
    if kind == "ecef":
        return f"+proj=geocent {ellipsoid_proj} +units=m +no_defs"
    if kind == "plane":
        return crs_definition(ellipsoid, projection, params, datum_transforms)
    raise ValueError(f"未知坐标类型: {kind}")


def crs_definition(ellipsoid, projection, params=None, datum_transforms=_DEFAULT_DATUM):
    """根据椭球 + 投影类型 + 参数生成平面投影 PROJ CRS 字符串。"""
    if params is None:
        params = {}
    ellipsoid_proj = ellipsoid_proj_string(ellipsoid, datum_transforms)

    if projection == "Gauss-Krüger-3":
        central_meridian = params.get("central_meridian", 105)
        return (
            f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} +k=1 +x_0=500000 +y_0=0 {ellipsoid_proj} +units=m +no_defs"
        )
    if projection == "Gauss-Krüger-6":
        central_meridian = params.get("central_meridian", 108)
        return (
            f"+proj=tmerc +lat_0=0 +lon_0={central_meridian} +k=1 +x_0=500000 +y_0=0 {ellipsoid_proj} +units=m +no_defs"
        )
    if projection == "UTM":
        zone = params.get("zone", 50)
        hemisphere = params.get("hemisphere", "north")
        # 兼容 ProjectionDialog 的全词 (northern/southern) 与早期缩写 (north/south)。
        hemisphere_flag = "+south" if hemisphere in ("south", "southern") else "+north"
        return f"+proj=utm +zone={zone} {hemisphere_flag} {ellipsoid_proj} +units=m +no_defs"
    if projection == "EPSG 3857":
        R = params.get("R", 6378137)
        return f"+proj=merc +a={R} +b={R} +lat_ts=0.0 +lon_0=0.0 +x_0=0 +y_0=0 +k=1.0 +units=m +no_defs"
    if projection == "Custom CRS":
        crs_string = params.get("crs_string", "").strip()
        if not crs_string:
            raise ValueError("Custom CRS 未输入字符串")
        try:
            pyproj.CRS.from_user_input(crs_string)
        except Exception as exc:
            raise ValueError(f"Custom CRS 解析失败: {crs_string!r}: {exc}") from exc
        return crs_string
    raise ValueError(f"未知的投影类型: {projection}")
