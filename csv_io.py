# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Transactional CSV output shared by the GUI and headless CLI."""

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


def ensure_distinct_paths(source, destination):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve() or (
        destination.exists() and os.path.samefile(source, destination)
    ):
        raise ValueError("输入与输出不能是同一个文件")


@contextmanager
def atomic_csv_output(source, destination):
    """Replace output only on success; never truncate the input or old output."""
    ensure_distinct_paths(source, destination)
    destination = Path(destination)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", newline="", encoding="utf-8", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            yield stream
        ensure_distinct_paths(source, destination)
        os.replace(temporary, destination)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
