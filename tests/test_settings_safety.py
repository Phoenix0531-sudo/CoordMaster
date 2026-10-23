"""Malformed preferences must not prevent a desktop launch."""
import pytest

from i18n import load_pref
from settings import load_display_preferences, save_display_preferences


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
