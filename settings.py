# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""User-owned configuration paths with non-destructive legacy import."""

import json
import os
import shutil
import sys
from pathlib import Path


def load_display_preferences():
    try:
        value = json.loads(config_path("display.json").read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def save_display_preferences(values):
    path = config_path("display.json")
    temporary = path.with_suffix(".json.new")
    temporary.write_text(json.dumps(values), encoding="utf-8")
    temporary.replace(path)


def config_path(name):
    override = os.environ.get("COORDMASTER_CONFIG_DIR")
    if override:
        directory = Path(override)
    elif os.name == "nt":
        directory = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming")) / "CoordMaster"
    elif sys.platform == "darwin":
        directory = Path.home() / "Library/Application Support/CoordMaster"
    else:
        directory = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "coordmaster"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / name
    legacy = Path.cwd() / name
    if not target.exists() and legacy.is_file() and legacy.resolve() != target.resolve():
        shutil.copy2(legacy, target)
    return target
