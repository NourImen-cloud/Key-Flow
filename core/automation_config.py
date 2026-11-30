"""Automation configuration data model and centralized validation."""

from dataclasses import dataclass
from typing import Any

from utils.validators import ensure_bool, ensure_in_choices, ensure_number_range

VALID_MODES = ("clipboard", "keyboard")
VALID_STOP_SHORTCUTS = ("esc", "ctrl+shift+s", "f12")


@dataclass
class AutomationConfig:
    """Stores validated automation parameters for a KeyFlow session."""

    mode: str = "keyboard"
    chars_per_second: float = 10.0
    initial_delay: float = 3.0
    line_delay: float = 0.0
    random_pause_enabled: bool = False
    random_pause_chance: float = 0.08
    random_pause_min: float = 0.4
    random_pause_max: float = 1.4
    preserve_indentation: bool = True
    preserve_newlines: bool = True
    auto_indent_compensation: bool = False
    require_confirmation: bool = True
    show_activity_indicator: bool = True
    stop_shortcut: str = "esc"
    target_name: str = "Active Window"

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        """Validate all configuration fields."""
        ensure_in_choices(self.mode, VALID_MODES, "mode")
        self.chars_per_second = ensure_number_range(
            self.chars_per_second, 1.0, 500.0, "chars_per_second"
        )
        self.initial_delay = ensure_number_range(
            self.initial_delay, 0.0, 30.0, "initial_delay"
        )
        self.line_delay = ensure_number_range(
            self.line_delay, 0.0, 10.0, "line_delay"
        )
        ensure_bool(self.random_pause_enabled, "random_pause_enabled")
        self.random_pause_chance = ensure_number_range(
            self.random_pause_chance, 0.0, 1.0, "random_pause_chance"
        )
        self.random_pause_min = ensure_number_range(
            self.random_pause_min, 0.05, 10.0, "random_pause_min"
        )
        self.random_pause_max = ensure_number_range(
            self.random_pause_max, 0.05, 15.0, "random_pause_max"
        )
        if self.random_pause_max < self.random_pause_min:
            self.random_pause_max = self.random_pause_min
        ensure_bool(self.preserve_indentation, "preserve_indentation")
        ensure_bool(self.preserve_newlines, "preserve_newlines")
        ensure_bool(self.auto_indent_compensation, "auto_indent_compensation")
        ensure_bool(self.require_confirmation, "require_confirmation")
        ensure_bool(self.show_activity_indicator, "show_activity_indicator")
        ensure_in_choices(self.stop_shortcut, VALID_STOP_SHORTCUTS, "stop_shortcut")

    @classmethod
    def from_settings(cls, settings: dict[str, Any], target_name: str = "Active Window") -> "AutomationConfig":
        """Create an AutomationConfig from a settings dictionary."""
        return cls(
            mode=settings.get("input_mode", "clipboard"),
            chars_per_second=float(settings.get("chars_per_second", 40.0)),
            initial_delay=float(settings.get("initial_delay", 3.0)),
            line_delay=float(settings.get("line_delay", 0.0)),
            random_pause_enabled=bool(settings.get("random_pause_enabled", False)),
            random_pause_chance=float(settings.get("random_pause_chance", 0.08)),
            random_pause_min=float(settings.get("random_pause_min", 0.4)),
            random_pause_max=float(settings.get("random_pause_max", 1.4)),
            preserve_indentation=bool(settings.get("preserve_indentation", True)),
            preserve_newlines=bool(settings.get("preserve_newlines", True)),
            auto_indent_compensation=bool(settings.get("auto_indent_compensation", False)),
            require_confirmation=bool(settings.get("require_confirmation", True)),
            show_activity_indicator=bool(settings.get("show_activity_indicator", True)),
            stop_shortcut=settings.get("stop_shortcut", "esc"),
            target_name=target_name,
        )
