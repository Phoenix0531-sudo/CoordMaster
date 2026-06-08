# CoordMaster

<div align="center">

A desktop coordinate conversion tool built with PySide6 and PROJ.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![PySide6](https://img.shields.io/badge/PySide-6.6-green)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

</div>

## Overview

CoordMaster is a desktop application for real-time bidirectional coordinate conversion among geodetic coordinates (latitude/longitude), ECEF Cartesian coordinates, and projected planar coordinates. It supports Gauss-Krueger, UTM, and Web Mercator projections via the PROJ library.

## Quick Start

```bash
pip install -r requirements.txt
python main.py
```

## Docker

```bash
docker build -t coordmaster .
docker run --rm coordmaster python -c "from core import CoordinateConverterCore; print('OK')"
```

*Note: Docker is for build verification only; the GUI requires a native display environment.*

## Repository

<https://github.com/Phoenix0531-sudo/CoordMaster>

## License

MIT License — see [LICENSE](LICENSE) for details.
