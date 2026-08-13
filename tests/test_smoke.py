# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Smoke tests — keep green on empty / thin packages."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_repo_has_readme():
    assert (ROOT / "README.md").exists()


def test_license_present():
    assert any((ROOT / n).exists() for n in ("LICENSE", "LICENSE.md", "LICENSE.txt"))


def test_entry_compiles():
    src = ROOT / "main.py"
    assert src.exists()
    compile(src.read_text(encoding="utf-8", errors="replace"), str(src), "exec")
