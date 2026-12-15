# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""User-owned configuration paths with non-destructive legacy import."""

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from threading import Lock

_save_lock = Lock()


def load_display_preferences():
    try:
        value = json.loads(config_path("display.json").read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def save_display_preferences(values):
    save_config_json("display.json", values)


def save_config_json(name, values, *, ensure_ascii=True, indent=None):
    """Publish a complete JSON snapshot using a private temporary file."""
    path = config_path(name)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.name}.", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(values, stream, ensure_ascii=ensure_ascii, indent=indent)
        with _save_lock:
            temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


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
