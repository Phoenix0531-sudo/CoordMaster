# Use Python 3.11 slim as base
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by PySide6
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1-mesa-glx \
    libegl1-mesa \
    libxkbcommon-x11-0 \
    libdbus-1-3 \
    libxcb-cursor0 \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency file and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY core.py main.py ui.py signals.py window.py projection_settings.json ./

# Default command: verify imports (GUI will not run in Docker)
CMD ["python", "-c", "from core import CoordinateConverterCore; print('CoordMaster imports OK')"]
