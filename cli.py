#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""coordmaster CLI —— 无头坐标转换（v0.2.0 Phase B）。

复用 core.CoordinateConverterCore + core.crs_for_kind 的纯数学路径，零
GUI 依赖、零新 pip 依赖，可用于脚本 / CI / 容器 pipeline。GUI 与 CLI 走同一套 CRS
构建逻辑（core.crs_for_kind / core.crs_definition）—— 单一真源，不会出现两份
不一致的投影字符串。

用法
----
单点（坐标值按 kind 语义按位填 --x/--y/--z）：

  # geodetic -> ECEF（WGS84）
  python cli.py geodetic ecef --x 39.9 --y 116.4 --z 50

  # geodetic -> 平面（UTM zone 50 北半球）
  python cli.py geodetic plane --projection UTM --zone 50 --hemisphere north \
      --x 39.9 --y 116.4 --z 50

  # ECEF -> 大地
  python cli.py ecef geodetic --x -2178657.083 --y 4388876.234 --z 4069505.748

坐标值按 source kind 语义：
  geodetic : --x=lat(度)  --y=lon(度)  --z=h(m)
  ecef     : --x=X(m)     --y=Y(m)      --z=Z(m)
  plane    : --x=x(m)     --y=y(m)      --z=h(m，默认 0)

批量（CSV，表头必须匹配 source kind 的列名）：
  python cli.py geodetic plane --projection UTM --zone 50 \
      --csv batch.csv --csv-out out.csv
  # 不给 --csv-out 则结果打到 stdout。

支持椭球：WGS84（默认）/ CGCS2000 / 北京54 / 国家80。
支持投影（plane kind 才用）：Gauss-Krüger-3 / Gauss-Krüger-6 / UTM / EPSG 3857 / Custom CRS。
"""

from __future__ import annotations

import argparse
import csv
import sys
from contextlib import nullcontext
from functools import partial
from pathlib import Path

from pyproj.exceptions import CRSError

from core import (
    CoordinateConverterCore,
    crs_for_kind,
)
from csv_io import atomic_csv_output

# source/target kind 合法值
_KINDS = ("geodetic", "ecef", "plane")
# 默认椭球
_DEFAULT_ELLIPSOID = "WGS84"
# 默认投影
_DEFAULT_PROJECTION = "EPSG 3857"
# CSV 各 kind 的列名顺序（= source 读取 / target 写入的列数与含义）
_CSV_COLUMNS = {
    "geodetic": ("lat", "lon", "h"),
    "ecef": ("x", "y", "z"),
    "plane": ("x", "y", "z"),
    # plane target 输出只有 2 列（无高程意义），用单独映射处理。
}
# plane 作为 target 时输出列名（2 列）。
_PLANE_OUT_COLUMNS = ("x_proj", "y_proj")


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="coordmaster",
        description="离线坐标转换 CLI（geodetic / ecef / plane 互转，复用 GUI 引擎，零网络依赖）。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("source_kind", choices=_KINDS, help="源坐标类型")
    p.add_argument("target_kind", choices=_KINDS, help="目标坐标类型")
    p.add_argument(
        "--x",
        type=float,
        help="第一坐标值（geodetic=纬度 deg / ecef=X m / plane=x m）",
    )
    p.add_argument(
        "--y",
        type=float,
        help="第二坐标值（geodetic=经度 deg / ecef=Y m / plane=y m）",
    )
    p.add_argument(
        "--z",
        type=float,
        default=None,
        help="第三坐标值（geodetic=高程 m / ecef=Z m / plane=高程 m，默认 0）",
    )
    p.add_argument("--ellipsoid", default=_DEFAULT_ELLIPSOID, help="椭球名（默认 WGS84）")
    p.add_argument("--projection", default=None, help='平面投影类型（plane kind 时必填，默认 "EPSG 3857"）')
    p.add_argument("--zone", type=int, default=None, help="UTM 带号（仅 UTM）")
    p.add_argument("--hemisphere", default=None, help="UTM 半球 north/south（或全词 northern/southern）")
    p.add_argument("--central-meridian", type=float, default=None, help="高斯-克吕格 中央经线（度）")
    p.add_argument("--crs-string", default=None, help="Custom CRS 透传字符串（仅 projection='Custom CRS'）")
    p.add_argument("--source-projection", default=None, help="源为 plane 时的投影类型（默认同 --projection）")
    p.add_argument("--source-crs", help="源 CRS（EPSG 编号或完整定义；优先于椭球/投影）")
    p.add_argument("--target-crs", help="目标 CRS（EPSG 编号或完整定义）")
    p.add_argument("--csv", default=None, help="批量输入 CSV 文件路径")
    p.add_argument("--csv-out", default=None, help="批量输出 CSV 路径（不填打到 stdout）")
    return p


def _projection_params(projection: str, args: argparse.Namespace) -> dict:
    """从 CLI 参数构造 core.crs_definition 需要的 params dict。"""
    params: dict = {}
    if projection == "UTM":
        if args.zone is not None:
            params["zone"] = args.zone
        if args.hemisphere is not None:
            params["hemisphere"] = args.hemisphere
    elif projection in ("Gauss-Krüger-3", "Gauss-Krüger-6"):
        if args.central_meridian is not None:
            params["central_meridian"] = args.central_meridian
    elif projection == "Custom CRS":
        if args.crs_string is not None:
            params["crs_string"] = args.crs_string
    # EPSG 3857 无可配参数（用引擎内置 R=6378137）
    return params


def _resolve_projection(args: argparse.Namespace, kind: str) -> str:
    """选择该侧 kind 的投影类型。plane 侧必须有 projection；默认 EPSG 3857。"""
    if kind != "plane":
        return ""
    return args.projection or _DEFAULT_PROJECTION


def _prepare_conversion(converter: CoordinateConverterCore, args: argparse.Namespace):
    """Resolve forms, coordinate order and CRS definitions once per invocation."""
    src_proj = args.source_projection or _resolve_projection(args, args.source_kind)
    tgt_proj = _resolve_projection(args, args.target_kind)
    src_params = _projection_params(src_proj, args)
    tgt_params = _projection_params(tgt_proj, args)
    # source / target 各自按 kind 取 CRS（P0 #5 的分流逻辑，GUI / CLI 同源）。
    source_crs = args.source_crs or crs_for_kind(args.ellipsoid, args.source_kind, src_proj, src_params)
    target_crs = args.target_crs or crs_for_kind(args.ellipsoid, args.target_kind, tgt_proj, tgt_params)
    if args.source_crs or args.target_crs:
        from pyproj import CRS

        for definition, kind in ((source_crs, args.source_kind), (target_crs, args.target_kind)):
            crs = CRS.from_user_input(definition)
            matches = {"geodetic": crs.is_geographic, "ecef": crs.is_geocentric, "plane": crs.is_projected}
            if not matches[kind]:
                raise ValueError(f"CRS {crs.name} does not match coordinate kind {kind}")
        transform = converter.prepare_crs(source_crs, target_crs, record_operation=False)

        def convert(x, y, z):
            first, second = (y, x) if args.source_kind == "geodetic" else (x, y)
            result = transform(first, second, z)
            if args.target_kind == "geodetic":
                return result[1], result[0], *result[2:]
            return result

        return convert
    return partial(converter.convert_point, src_kind=args.source_kind, tgt_kind=args.target_kind,
                   source_crs=source_crs, target_crs=target_crs)


def _run_single(converter, args) -> int:
    """单点模式：读 --x/--y/--z，打印结果到 stdout。z 缺省 0。"""
    missing = []
    if args.x is None:
        missing.append("--x")
    if args.y is None:
        missing.append("--y")
    if args.source_kind == "ecef" and args.z is None:
        missing.append("--z")  # ECEF 必须 3D
    if missing:
        print(f"错误：单点模式缺少 {missing}（针对 source_kind={args.source_kind}）", file=sys.stderr)
        return 2
    # Explicit CRS mode distinguishes missing height from a supplied zero.
    z = args.z if args.source_crs or args.target_crs else (args.z if args.z is not None else 0.0)
    result = _prepare_conversion(converter, args)(args.x, args.y, z)
    # 格式化输出：按 target kind 命名。
    print(" ".join(f"{v:.6f}" for v in result))
    return 0


def _run_csv(converter, args) -> int:
    """批量模式：读 CSV，按 source_kind 列名解析，转换后写 target_kind 列名。"""
    in_path = Path(args.csv)
    if not in_path.is_file():
        print(f"错误：CSV 输入不存在: {in_path}", file=sys.stderr)
        return 2
    # output 列名：plane target 输出 2 列，其余 3 列。
    if args.target_kind == "plane":
        out_cols = _PLANE_OUT_COLUMNS + (("h",) if args.source_crs or args.target_crs else ())
    else:
        out_cols = _CSV_COLUMNS[args.target_kind]
    with in_path.open("r", encoding="utf-8-sig", newline="") as f_in:
        reader = csv.DictReader(f_in, strict=True)
        src_cols = _CSV_COLUMNS[args.source_kind]
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)):
            raise ValueError("CSV 表头包含重复列名")
        missing_cols = [c for c in src_cols if c not in headers]
        if missing_cols:
            print(f"错误：CSV 表头缺列 {missing_cols}", file=sys.stderr)
            return 2
        convert = _prepare_conversion(converter, args)
        output = atomic_csv_output(in_path, args.csv_out) if args.csv_out else nullcontext(sys.stdout)
        n_in = n_ok = 0
        with output as stream:
            writer = csv.writer(stream)
            writer.writerow(out_cols)
            for row in reader:
                n_in += 1
                try:
                    if None in row or any(value is None for value in row.values()):
                        raise ValueError("CSV 行列数与表头不一致")
                    vals = [float(row[c]) for c in src_cols]
                    result = convert(*vals)
                except (ValueError, KeyError, TypeError) as exc:
                    writer.writerow(["#ERR:" + str(exc).replace(",", ";")] + [""] * (len(out_cols) - 1))
                    continue
                writer.writerow([f"{v:.6f}" for v in result] + [""] * (len(out_cols) - len(result)))
                n_ok += 1
    print(f"# processed {n_ok}/{n_in} rows", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    if (args.source_kind == "plane" and args.projection is None
            and args.source_projection is None and args.source_crs is None):
        # source 是 plane 必须知道投影才能构建源 CRS。
        print("错误：source_kind=plane 时需 --projection 或 --source-projection 指定源投影。", file=sys.stderr)
        return 2
    converter = CoordinateConverterCore()
    try:
        if args.csv:
            return _run_csv(converter, args)
        return _run_single(converter, args)
    except (ValueError, OSError, CRSError, csv.Error) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
