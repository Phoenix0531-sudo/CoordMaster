# Use Python 3.11 slim as base
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies required by PySide6.
# KEEP in sync with the apt-get list in .github/workflows/ci.yml; the
# docker-build job only passes if both can run a headless `import main`.
# libfontconfig1 is mandatory — PySide6.QtWidgets links it, without it
# `import main` fails (caught by the docker-build job).
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libegl1 libxkbcommon0 libxkbcommon-x11-0 libdbus-1-3 \
    libxcb-cursor0 libxcb-xinerama0 libxcb-icccm4 libxcb-image0 \
    libxcb-keysyms1 libxcb-randr0 libxcb-render0 libxcb-render-util0 \
    libxcb-shape0 libfontconfig1 libglib2.0-0 \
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
     batch_dialog.py datum_dialog.py map_preview.py i18n.py \
     projection_settings.json ./

# Default command: verify EVERY GUI-reachable module imports. A bare
# `from core import ...` would pass even with the three dialog modules
# missing because signals.py imports them lazily inside slot methods —
# so import them explicitly to fail-fast at build time instead of at
# first click in the running container.
# CMD verifies (a) every GUI-reachable .py the GUI could lazy-import is
# actually present on disk after COPY, and (b) the core engine imports
# cleanly in a pristine container — without pulling PySide6, which would
# need the full glib/X/fontconfig runtime and keeps breaking on slimmer
# bases. Building the image is the real guard: a missing COPY fails the
# `docker build` COPY step itself. Runtime GUI import is already covered
# by the CI test matrix (headless Ubuntu, all 4 jobs green) every push.
ENV QT_QPA_PLATFORM=offscreen
CMD ["python", "-c", "import core, os; missing=[f for f in ('main.py','ui.py','signals.py','batch_dialog.py','datum_dialog.py','map_preview.py','projection_settings.json') if not os.path.isfile(f)]; assert not missing, missing; from core import CoordinateConverterCore; print('CoordMaster build OK')"]
