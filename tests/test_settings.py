"""Unit tests for SettingsManager persistence and corruption recovery."""

import json

from config.settings import SettingsManager


def test_corrupted_settings_restores_defaults(tmp_path):
    defaults_path = tmp_path / "defaults.json"
    defaults_path.write_text(
        json.dumps({"theme": "dark", "input_mode": "clipboard", "initial_delay": 3.0}),
        encoding="utf-8",
    )
    user_path = tmp_path / "user_settings.json"
    user_path.write_text("{not valid json!!!", encoding="utf-8")

    mgr = SettingsManager(defaults_path=defaults_path, user_settings_path=user_path)
    assert mgr.get("theme") == "dark"
    assert mgr.get("input_mode") == "clipboard"
    # Recovery should also rewrite valid JSON to user_path
    reloaded = json.loads(user_path.read_text(encoding="utf-8"))
    assert reloaded["theme"] == "dark"


def test_update_and_reset_settings(tmp_path):
    defaults_path = tmp_path / "defaults.json"
    defaults_path.write_text(
        json.dumps({"theme": "dark", "input_mode": "clipboard", "initial_delay": 3.0}),
        encoding="utf-8",
    )
    user_path = tmp_path / "user_settings.json"

    mgr = SettingsManager(defaults_path=defaults_path, user_settings_path=user_path)
    mgr.update({"theme": "light", "initial_delay": 5.0})
    assert mgr.get("theme") == "light"
    assert mgr.get("initial_delay") == 5.0

    mgr.reset_to_defaults()
    assert mgr.get("theme") == "dark"
    assert mgr.get("initial_delay") == 3.0
