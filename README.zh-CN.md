<p align="center">
  <img src="./assets/readme/hero.svg" width="100%"
       alt="CoordMaster — 桌面坐标转换，PySide6 + pyproj">
</p>

<p align="center">
  <a href="https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml"><img src="https://github.com/Phoenix0531-sudo/CoordMaster/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/Phoenix0531-sudo/CoordMaster/releases/latest"><img src="https://img.shields.io/github/v/release/Phoenix0531-sudo/CoordMaster?color=blue&label=release" alt="最新发行版"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue" alt="Python 3.10+">
  <!-- 测试数量在每次发版时手动维护；发版时更新该数字 -->
  <img src="https://img.shields.io/badge/tests-159%20passed-brightgreen" alt="测试：159 项通过">
  <img src="https://raw.githubusercontent.com/Phoenix0531-sudo/CoordMaster/master/assets/readme/coverage.svg" alt="coverage">
  <img src="https://img.shields.io/badge/PySide6-6.6%2B-green" alt="PySide6 6.6+">
  <img src="https://img.shields.io/badge/pyproj-3.0%2B-orange" alt="pyproj 3.0+">
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.zh-CN.md">中文</a>
</p>

---

面向测绘 / GIS 的桌面小工具:选择源 / 目标坐标系, 进行坐标转换并在 PySide6 界面中查看结果。转换由 **[pyproj](https://pyproj4.github.io/pyproj/stable/)**（PROJ 的 Python 绑定）驱动, 每条几何路径都已与 PROJ oracle 在 1 米容差下核对一致。

> 精度说明 — 用于交互式、本地生产力场景。关键测绘结果请用经认证的软件复核。

## 预览与真值证明

应用界面,旁边是一个经 pyproj oracle 校验过的真实转换样本:

<table align="center" role="presentation"><tr>
<td width="60%" align="center" valign="middle"><img src="docs/screenshots/preview.png" alt="CoordMaster 主窗口:源 / 目标坐标系选择器与转换输出" width="100%"></td>
<td width="40%" align="center" valign="middle"><img src="./assets/readme/proof.svg" alt="CoordMaster 数值证明:北京大地样本转 ECEF,与 pyproj oracle 差值为 0 米" width="100%"></td>
</tr></table>

**验证点(北京样本, WGS84):** 大地坐标 `39.912055°N · 116.404167°E · h=50 m` → ECEF `X=−2,178,657.08 m · Y=4,388,876.23 m · Z=4,069,505.75 m` — 与 pyproj oracle `Δ=0 m`。六条路径与各投影在 `tests/` 的 159 个测试中全部跑通。

## 六条转换路径

<p align="center">
  <img src="./assets/readme/paths.svg" width="100%"
       alt="三种坐标系之间的六条有向路径:大地 ⇄ ECEF, 大地 ⇄ 投影平面, ECEF ⇄ 投影平面">
</p>

| # | 方向 | 维度 | 说明 |
| --- | ------ | ------ | ------ |
| 1 | 大地坐标 → ECEF | 3D | 经纬度高 → 空间直角 X/Y/Z |
| 2 | ECEF → 大地坐标 | 3D | 空间直角 X/Y/Z → 经纬度高 |
| 3 | 大地坐标 → 投影平面 | 2D | 经纬度 → 平面 x/y |
| 4 | 投影平面 → 大地坐标 | 2D | 平面 x/y → 经纬度 |
| 5 | ECEF → 投影平面 | 2D | 丢高程维 |
| 6 | 投影平面 → ECEF | 3D | 传入的高度作为 Z |

**工具解析器**

- **十进制度 ↔ 度分秒(DMS)**(`39:54:43.39N` ↔ `39.912055`),含浮点进位修正。
- 通用 `transform_coordinates(x, y, z=None)`,通过 `pyproj.Transformer.from_crs(..., always_xy=True)` 支持任意 `source_crs` → `target_crs` 对。

### 支持的投影

- **高斯-克吕格 3° 带** 和 **高斯-克吕格 6° 带**
- **UTM**(南北半球,含带号范围校验)
- **Web Mercator — EPSG:3857**
- **自定义 CRS (Custom CRS)** — 可输入任意 EPSG 代码 (`EPSG:4326`、`EPSG:4490`)、完整 PROJ 字符串 (`+proj=utm +zone=50 +south`) 或 WKT。**Validate** 按钮会在保存前让 PROJ 先解析一次，让拼写错在转换前曝露而不是静默崩。

投影参数持久化到 `projection_settings.json`。输入与输出选择*同*坐标系(如 ECEF → ECEF)时弹一个"无需转换"提示框, 而非静默不响应。UI 下拉框文字使用带连字符形式(`Gauss-Krüger-3` / `Gauss-Krüger-6`), 转换引擎与之完全匹配。自定义 CRS 旁路了带连字符名字链—— 对话框透传原始 EPSG/PROJ 字符串直达引擎，露出 `core.py` 原本就 CRS-agnostic 的能力，且不改 `ui.py` (Qt Designer 生成源)。

## 批量 CSV

**文件 → 批量 CSV 转换…** 打开一个对话框，批量转换三列十进制坐标 CSV，不干扰主面板的单点选择。调度函数 `core.convert_point` 按 `(源 kind, 目标 kind)` 把每行路由到 GUI 用的同一套六个 `pyproj` 原子转换——不写第二条代码路径。对话框内部独立选 kind/椭球/投影，与主面板 combo 互不干扰。表头行 (`lat/lon/h`、`x/y/z`、大小写不敏感)、空行与解析失败行被跳过并汇总上报；进度条跟踪行数。平面目标输出两列（无高程），ECEF / 大地目标输出三列。

## Datum（7 参数 Helmert）

**文件 → 数据变换参数…** 让你为每个椭球 (WGS84 / CGCS2000 / 北京54 / 西安80) 填入 7 参数 Helmert (`+towgs84`) 值。默认全为 `0,0,0,0,0,0,0`（与 WGS84 重合，等同于老代码隐含 identity）。贴入区域官方发布的参数后，只要源与目标椭球不同就会触发真实的 A → WGS84 → B datum 变换。Validate 按钮先丢 PROJ 检一次生成的 CRS 才能保存；设置持久化到 `datum_transforms.json`，下次会话恢复。全部四个椭球（含 WGS84）的参数都可用户覆盖（以往 WGS84 因硬编码 `+datum=WGS84` 不能被改）。

## 地图预览（离线）

**文件 → 地图预览…** 打开一张用 QPainter 自绘的世界经纬网，把最近一次转换中真正写过经纬的点画在真实地理位置上。零网络、零新 pip 依赖，在 CI 的 `QT_QPA_PLATFORM=offscreen` 下完全可跑。**自 v0.4.0 起同一画布也以常驻 dock 面板的形式嵌入主窗右侧**（`文件 → 嵌入地图面板` 可切换显隐）；每次转换成功后嵌入面板自动刷新，无需打开任何弹窗即可看到最新的输入点（蓝）/输出点（红）。输入点（蓝）仅在单点源页为大地坐标时捕获；输出点（红）在任意目标为大地的转换后捕获——所以 ECEF→大地、平面→大地也能在地球上看到答案位置。**悬停**画布会在状态行实时显示光标所在像素的 (lon, lat)；**点击**画布把像素反算为 (lon, lat) 并填入手动输入框。手动/点击点可叠加在转换点之上。超界点裁掉，画布坐标用 float 运算保证亚像素精确往返。

## CLI（无头）

`cli.py` 是一个**不依赖 PySide6** 的独立无头转换器，复用 `core.py` 的 CRS 构建器，所以无 GUI 路径跟桌面端用同一套几何数学，却完全不 import 任何 Qt 模块。单点转换覆盖全部六条路径（大地 / ECEF / 平面 ↔ 大地 / ECEF / 平面）；批量 CSV 模式与 GUI 批量对话框用的 `core.convert_point` 调度器一致。同类转换直接报 `ValueError`，不静默返回原值。无需启动 GUI 即可跑：

```bash
python cli.py single --src-ellipsoid WGS84 --src-kind geodetic \
                   --tgt-ellipsoid WGS84 --tgt-kind ecef \
                   --lat 39.912055 --lon 116.404167 --h 50
python cli.py batch --src-ellipsoid WGS84 --src-kind geodetic \
                   --tgt-ellipsoid WGS84 --tgt-kind plane \
                   --input pts.csv --output out.csv
```

运行 `python cli.py --help` 查看完整参数列表（`single` 与 `batch` 两个子命令也都支持 `--help`）。

## 国际化（EN / ZH）

**设置 → 语言/Language** 加一个可勾选子菜单，含 **English** 和 **中文** 两项，运行时一次性翻转 `ui.py` 的所有标签、菜单标题、下拉项、按钮及程序期注入的菜单动作/标签——不改 Qt Designer 生成的 `ui.py`。引擎与 `retranslateUi` 1:1 镜像两套字符串表。选择持久化到 `language.json`，下次启动恢复。默认 **中文**（项目中文优先），English 是显式 opt-in。对国际用户和两种区域脚本化 GUI 都有用。

## 架构

```mermaid
flowchart TD
    main["main.py<br/>入口 + MainWindow"] --> ui["ui.py<br/>Qt 控件 (Ui_COORD)"]
    main --> signals["signals.py<br/>SignalHandler + 对话框"]
    signals --> core["core.py<br/>CoordinateConverterCore"]
    signals -.读写.-> cfg[("projection_settings.json")]
    core --> pyproj["pyproj / PROJ<br/>坐标转换"]
    ui_src["ui.ui<br/>Qt Designer 源"] -.生成.-> ui
```

分层职责清晰:

- **`ui.ui`** — Qt Designer 源, 生成 `ui.py`。
- **`ui.py`** — 生成的控件树(`Ui_COORD`), 不含业务逻辑。
- **`signals.py`** — `SignalHandler` 把用户操作接到转换流程;承载投影选择对话框与 JSON 持久化。
- **`core.py`** — `CoordinateConverterCore`:构建在 pyproj 之上的纯转换引擎。
- **`main.py`** — 组装 `QMainWindow` 并启动 Qt 事件循环。

## 安装 / 运行

```bash
git clone https://github.com/Phoenix0531-sudo/CoordMaster.git
cd CoordMaster
pip install -r requirements.txt   # 或:uv sync
python main.py
```

测试:

```bash
pytest tests/     # 159 tests, ~0.8 s（CI 覆盖率门槛 85%）
```

要求 Python ≥ 3.10、PySide6 ≥ 6.6、pyproj ≥ 3.0。

### Docker(仅用于构建校验)

GUI 需要本地显示环境, 镜像仅做导入校验:

```bash
docker build -t coordmaster .
docker run --rm coordmaster python -c "from core import CoordinateConverterCore; print('CoordMaster imports OK')"
```

## 范围

- **纳入:** 交互式 CRS 转换、批量坐标检视、本地生产力。
- **不纳入:** 认证级地籍 / 大地生产 —— 关键结果请用授权软件复核。

## 许可证

MIT。详见 [LICENSE](LICENSE)。
