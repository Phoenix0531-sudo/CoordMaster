# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
"""Ensure every committed .py carries an SPDX license header (ui.py is exempt:
Qt Designer regenerates it). Run as a pre-commit local hook so the rule is
local-only (CI does not enforce headers — this is portfolio polish, not a gate).

Usage from .pre-commit-config.yaml:
    - id: license-headers
      name: license headers (SPDX)
      language: system
      entry: python scripts/check_license_headers.py
      files: \\.py$
"""

from __future__ import annotations

import sys
from pathlib import Path

EXEMPT = {"ui.py"}
MARKER = "SPDX-License-Identifier"
COPYRIGHT = "SPDX-FileCopyrightText"


def check(paths: list[str]) -> int:
    bad: list[Path] = []
    for raw in paths:
        p = Path(raw).resolve()
        if not p.is_file() or p.name in EXEMPT:
            continue
        try:
            head = p.read_text(encoding="utf-8").splitlines()[:5]
        except OSError:
            bad.append(p)
            continue
        if not any(MARKER in line for line in head) or not any(COPYRIGHT in line for line in head):
            bad.append(p)
    if not bad:
        return 0
    print("Missing SPDX license header in:")
    for p in bad:
        print(f"  {p.name}  (add these two lines at the top):")
        print("    # SPDX-License-Identifier: MIT")
        print("    # SPDX-FileCopyrightText: 2026 Project Contributors")
    return 1


if __name__ == "__main__":
    sys.exit(check(sys.argv[1:]))
