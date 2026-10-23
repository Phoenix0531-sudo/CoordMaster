# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: 2026 Project Contributors
import pytest


@pytest.fixture(autouse=True)
def isolated_configuration(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    monkeypatch.setenv("COORDMASTER_CONFIG_DIR", str(tmp_path / "config"))
