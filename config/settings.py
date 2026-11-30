"""Persistent JSON settings management with validation and recovery."""

import json
from pathlib import Path
from typing import Any

from utils.logger import get_logger
from utils.validators import ensure_bool, ensure_in_choices, ensure_number_range

logger = get_logger("settings")

VALID_THEMES = ("dark", "light")
VALID_INPUT_MODES = ("clipboard", "keyboard")
VALID_STOP_SHORTCUTS = ("esc", "ctrl+shift+s", "f12")


class SettingsManager:
    """Loads, validates, persists, and resets KeyFlow application settings."""

    def __init__(
        self,
        defaults_path: Path | None = None,
        user_settings_path: Path | None = None,
    ) -> None:
        base_dir = Path(__file__).resolve().parent
        self.defaults_path = defaults_path or (base_dir / "defaults.json")
        self.user_settings_path = user_settings_path or (base_dir / "user_settings.json")
        self._defaults = self._load_defaults()
        self._settings: dict[str, Any] = dict(self._defaults)
        self.load()

    def _load_defaults(self) -> dict[str, Any]:
        """Read baseline defaults from defaults.json."""
        try:
            data = json.loads(self.defaults_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError) as exc:
            logger.error("Failed to read defaults.json: %s", exc)

        return {
            "theme": "dark",
            "input_mode": "keyboard",
            "chars_per_second": 10.0,
            "initial_delay": 3.0,
            "line_delay": 0.0,
            "random_pause_enabled": True,
            "random_pause_chance": 0.08,
            "random_pause_min": 0.4,
            "random_pause_max": 1.4,
            "preserve_indentation": True,
            "preserve_newlines": True,
            "auto_indent_compensation": False,
            "require_confirmation": True,
            "show_activity_indicator": True,
            "hide_to_tray_on_start": True,
            "stop_shortcut": "esc",
            "max_file_size_mb": 2,
            "default_language": "python",
        }

    def load(self) -> dict[str, Any]:
        """Load user settings, falling back to defaults on missing or corrupt JSON."""
        if not self.user_settings_path.exists():
            self._settings = dict(self._defaults)
            return dict(self._settings)

        try:
            raw = json.loads(self.user_settings_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Settings root must be a JSON object.")
            self._settings = self._sanitize(raw)
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            logger.warning("Corrupted or unreadable settings (%s); restoring defaults.", exc)
            self._settings = dict(self._defaults)
            self.save()

        return dict(self._settings)

    def _sanitize(self, raw: dict[str, Any]) -> dict[str, Any]:
        """Merge raw settings with defaults and validate every known field."""
        merged = dict(self._defaults)
        merged.update(raw)

        validators: dict[str, Any] = {
            "theme": lambda v: ensure_in_choices(v, VALID_THEMES, "theme"),
            "input_mode": lambda v: ensure_in_choices(v, VALID_INPUT_MODES, "input_mode"),
            "chars_per_second": lambda v: ensure_number_range(v, 1.0, 500.0, "chars_per_second"),
            "initial_delay": lambda v: ensure_number_range(v, 0.0, 30.0, "initial_delay"),
            "line_delay": lambda v: ensure_number_range(v, 0.0, 10.0, "line_delay"),
            "random_pause_enabled": lambda v: ensure_bool(v, "random_pause_enabled"),
            "random_pause_chance": lambda v: ensure_number_range(v, 0.0, 1.0, "random_pause_chance"),
            "random_pause_min": lambda v: ensure_number_range(v, 0.05, 10.0, "random_pause_min"),
            "random_pause_max": lambda v: ensure_number_range(v, 0.05, 15.0, "random_pause_max"),
            "preserve_indentation": lambda v: ensure_bool(v, "preserve_indentation"),
            "preserve_newlines": lambda v: ensure_bool(v, "preserve_newlines"),
            "auto_indent_compensation": lambda v: ensure_bool(v, "auto_indent_compensation"),
            "require_confirmation": lambda v: ensure_bool(v, "require_confirmation"),
            "show_activity_indicator": lambda v: ensure_bool(v, "show_activity_indicator"),
            "hide_to_tray_on_start": lambda v: ensure_bool(v, "hide_to_tray_on_start"),
            "stop_shortcut": lambda v: ensure_in_choices(v, VALID_STOP_SHORTCUTS, "stop_shortcut"),
            "max_file_size_mb": lambda v: int(ensure_number_range(v, 1, 20, "max_file_size_mb")),
        }

        sanitized = dict(self._defaults)
        for key, value in merged.items():
            if key in validators:
                try:
                    sanitized[key] = validators[key](value)
                except ValueError as exc:
                    logger.warning("Invalid setting '%s': %s; using default.", key, exc)
                    sanitized[key] = self._defaults.get(key)
            elif key == "default_language" and isinstance(value, str) and value.strip():
                sanitized[key] = value.strip().lower()

        return sanitized

    def get(self, key: str, default: Any = None) -> Any:
        """Return a setting value by key."""
        return self._settings.get(key, default)

    def all(self) -> dict[str, Any]:
        """Return a shallow copy of all current settings."""
        return dict(self._settings)

    def update(self, changes: dict[str, Any], save: bool = True) -> dict[str, Any]:
        """Validate and apply setting updates."""
        candidate = dict(self._settings)
        candidate.update(changes)
        self._settings = self._sanitize(candidate)
        if save:
            self.save()
        return dict(self._settings)

    def save(self) -> None:
        """Persist current settings to disk."""
        self.user_settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.user_settings_path.write_text(
            json.dumps(self._settings, indent=2),
            encoding="utf-8",
        )

    def reset_to_defaults(self, save: bool = True) -> dict[str, Any]:
        """Reset all settings back to defaults.json values."""
        self._settings = dict(self._defaults)
        if save:
            self.save()
        return dict(self._settings)
