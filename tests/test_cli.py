# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Phase B (v0.2.0) CLI 回归测试。

`cli.main()` 是纯函数（返回退出码），不 import 任何 PySide6——验证 CLI 走的是
core 的纯数学路径，且与 GUI 同源（core.crs_for_kind）。覆盖：
1. geodetic -> ECEF 单点输出匹配 pyproj oracle（Beijing 点，1m tolerance）。
2. ECEF -> geodetic 反解回原点（1m tolerance）。
3. geodetic -> plane（UTM zone 50 北）输出是真投影坐标，不是原样 lon/lat（会差百万米）。
4. 同 kind 拒绝并退 2。
5. 缺 --x 单点退 2。
6. CSV 批量：geodetic -> plane，表头与行数正确，数值合理。
7. CSV 输出到文件（--csv-out）可写、行数吻合。
8. CLI 不 import PySide6（零 GUI 依赖，可用进容器 pipeline）。
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli  # noqa: E402


def _run(args, capsys):
    """调 cli.main(argv)，返回 (rc, out, err)。"""
    rc = cli.main(args)
    cap = capsys.readouterr()
    return rc, cap.out.strip(), cap.err.strip()


def test_geodetic_to_ecef_matches_oracle(capsys):
    rc, out, _err = _run(["geodetic", "ecef", "--x", "39.9", "--y", "116.4", "--z", "50"], capsys)
    assert rc == 0, out
    parts = [float(v) for v in out.split()]
    # 与 test_projection_matrix 同源 oracle：WGS84 北京点 ECEF
    assert abs(parts[0] - -2178657.083) < 1.0
    assert abs(parts[1] - 4388876.234) < 1.0
    assert abs(parts[2] - 4069505.748) < 1.0


def test_ecef_to_geodetic_roundtrip(capsys):
    rc, out, _err = _run(
        ["ecef", "geodetic", "--x", "-2178657.083", "--y", "4388876.234", "--z", "4069505.748"],
        capsys,
    )
    assert rc == 0, out
    lat, lon, h = [float(v) for v in out.split()]
    assert abs(lat - 39.9) < 1e-3
    assert abs(lon - 116.4) < 1e-3
    assert abs(h - 50.0) < 1e-3


def test_geodetic_to_plane_utm_is_real_projection(capsys):
    rc, out, _err = _run(
        [
            "geodetic",
            "plane",
            "--projection",
            "UTM",
            "--zone",
            "50",
            "--hemisphere",
            "north",
            "--x",
            "39.9",
            "--y",
            "116.4",
            "--z",
            "50",
        ],
        capsys,
    )
    assert rc == 0, out
    xp, yp = [float(v) for v in out.split()]
    # UTM zone 50N for 北京 (~39.9N 116.4E) 落在东伪偏 ~500000 附近、北 ~4.4e6 附近。
    # 关键回归：绝不能等于原样 (lon=116.4, lat=39.9) —— 那是 P0 #5 的静默错症状。
    assert abs(xp - 116.4) > 1000, (xp, yp)
    assert abs(yp - 39.9) > 1000, (xp, yp)
    # 具体范围（UTM50N 北京）：easting ∈ [400000, 600000]，northing ∈ [4e6, 5e6]
    assert 400000 < xp < 600000, (xp, yp)
    assert 4_000_000 < yp < 5_000_000, (xp, yp)


def test_same_crs_identity(capsys):
    rc, out, err = _run(["geodetic", "geodetic", "--x", "39.9", "--y", "116.4"], capsys)
    assert rc == 0
    assert [float(value) for value in out.split()] == [39.9, 116.4, 0]
    assert not err


def test_explicit_crs_requires_height_for_ecef(capsys):
    rc, _, err = _run([
        "geodetic", "ecef", "--source-crs", "EPSG:4326", "--target-crs", "EPSG:4978",
        "--x", "0", "--y", "0",
    ], capsys)
    assert rc == 2
    assert "explicit height" in err


def test_explicit_crs_axis_order(capsys):
    rc, out, _ = _run([
        "geodetic", "plane", "--source-crs", "EPSG:4326", "--target-crs", "EPSG:32650",
        "--x", "0", "--y", "117",
    ], capsys)
    assert rc == 0
    assert [float(value) for value in out.split()] == [500000, 0]


def test_single_missing_x_rejected(capsys):
    rc, _out, err = _run(["geodetic", "ecef", "--y", "116.4", "--z", "50"], capsys)
    assert rc == 2
    assert "缺少" in err


def test_csv_batch_geodetic_to_plane(tmp_path, capsys):
    inp = tmp_path / "in.csv"
    inp.write_text("lat,lon,h\n39.9,116.4,50\n0.0,-123.0,10\n", encoding="utf-8")
    rc, out, _err = _run(
        ["geodetic", "plane", "--projection", "UTM", "--zone", "50", "--hemisphere", "north", "--csv", str(inp)],
        capsys,
    )
    assert rc == 0, out
    lines = [l for l in out.splitlines() if l and not l.startswith("#")]
    # 表头 + 2 数据行
    assert lines[0] == "x_proj,y_proj", lines[0]
    assert len(lines) == 3, out
    r1 = [float(v) for v in lines[1].split(",")]
    assert 400000 < r1[0] < 600000 and 4_000_000 < r1[1] < 5_000_000, r1


def test_csv_out_to_file(tmp_path, capsys):
    inp = tmp_path / "in.csv"
    outp = tmp_path / "out.csv"
    inp.write_text("lat,lon,h\n39.9,116.4,50\n", encoding="utf-8")
    rc, _out, _err = _run(
        ["geodetic", "ecef", "--csv", str(inp), "--csv-out", str(outp)],
        capsys,
    )
    assert rc == 0
    text = outp.read_text(encoding="utf-8").strip().splitlines()
    assert text[0] == "x,y,z", text[0]
    vals = [float(v) for v in text[1].split(",")]
    assert abs(vals[0] - -2178657.083) < 1.0


def test_csv_invalid_schema_preserves_existing_output(tmp_path, capsys):
    source = tmp_path / 'in.csv'
    output = tmp_path / 'out.csv'
    args = ['geodetic', 'ecef', '--csv', str(source), '--csv-out', str(output)]
    output.write_bytes(b'existing data\n')
    for text in ('lat,lon,h,lon\n0,117,42,120\n', 'lat,lon,h\n0,117,42\n"unterminated\n'):
        source.write_text(text, encoding='utf-8')
        rc, _, _ = _run(args, capsys)
        assert rc == 2
        assert output.read_bytes() == b'existing data\n'
        assert not list(tmp_path.glob('*.tmp'))


def test_legacy_projected_to_geodetic_csv_keeps_header_width(tmp_path, capsys):
    source = tmp_path / 'in.csv'
    source.write_text('x,y,z\n500000,0,42\n', encoding='utf-8')
    rc, out, _ = _run(['plane', 'geodetic', '--projection', 'UTM', '--zone', '50', '--csv', str(source)], capsys)
    assert rc == 0
    assert out.splitlines() == ['lat,lon,h', '0.000000,117.000000,']


def test_cli_imports_no_pyside6():
    """CLI 源码不引用 Qt —— 零 GUI 依赖才能进容器 pipeline。"""
    src = Path(cli.__file__).read_text(encoding="utf-8")
    assert "PySide6" not in src, "cli.py must not reference PySide6 (headless pipeline contract)"
