# Use Python 3.11 slim as base
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by PySide6
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libegl1 \
    libxkbcommon-x11-0 \
    libdbus-1-3 \
    libxcb-cursor0 \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency file and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source — every top-level .py the GUI reaches via
# SignalHandler's lazy imports (batch_dialog / datum_dialog / map_preview)
# MUST be listed here; missing files surface as ModuleNotFoundError only
# when the user clicks the corresponding File menu entry inside the
# container (CI does not build this Dockerfile, so the gap was invisible).
COPY core.py main.py ui.py signals.py \
     batch_dialog.py datum_dialog.py map_preview.py \
     projection_settings.json ./

# Default command: verify EVERY GUI-reachable module imports. A bare
# `from core import ...` would pass even with the three dialog modules
# missing because signals.py imports them lazily inside slot methods —
# so import them explicitly to fail-fast at build time instead of at
# first click in the running container.
CMD ["python", "-c", "import core, main, signals, ui, batch_dialog, datum_dialog, map_preview; print('CoordMaster imports OK')"]
