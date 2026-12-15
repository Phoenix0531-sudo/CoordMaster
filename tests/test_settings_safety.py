"""Malformed preferences must not prevent a desktop launch."""
import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from i18n import load_pref
from settings import load_display_preferences, save_config_json, save_display_preferences


def test_preferences_remain_complete_when_writers_overlap(tmp_path):
    config = tmp_path / 'config'
    path = config / 'display.json'
    snapshots = [{'theme': theme, 'payload': str(theme) * 1000} for theme in (1, 2)]
    with ThreadPoolExecutor(max_workers=2) as workers:
        list(workers.map(save_display_preferences, snapshots))
    assert json.loads(path.read_bytes()) in snapshots
    assert list(config.iterdir()) == [path]


def test_failed_serialization_preserves_previous_preferences(tmp_path):
    save_display_preferences({'theme': 1})
    with pytest.raises(TypeError):
        save_config_json('display.json', {'theme': object()})
    assert load_display_preferences() == {'theme': 1}
    assert sorted(path.name for path in (tmp_path / 'config').iterdir()) == ['display.json']


@pytest.mark.parametrize('payload', ['[]', 'null', '7', '"en"', '{broken'])
def test_invalid_language_shape(tmp_path, monkeypatch, payload):
    monkeypatch.setenv('COORDMASTER_CONFIG_DIR', str(tmp_path))
    path = tmp_path / 'language.json'
    path.write_text(payload, encoding='utf-8')
    assert load_pref() == 'zh'
    assert path.read_text(encoding='utf-8') == payload


def test_unwritable_config_is_safe(tmp_path, monkeypatch):
    blocked = tmp_path / 'not-a-directory'
    blocked.write_text('user data')
    monkeypatch.setenv('COORDMASTER_CONFIG_DIR', str(blocked))
    assert load_pref() == 'zh'
    assert load_display_preferences() == {}
    with pytest.raises(OSError):
        save_display_preferences({'theme': 2})
    assert blocked.read_text() == 'user data'
