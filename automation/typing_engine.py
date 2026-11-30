"""Typing engine coordinating controlled text entry and progress reporting."""

from collections.abc import Callable
import random

from automation.cancellation import CancellationToken
from automation.input_adapter import InputAdapter
from core.automation_config import AutomationConfig
from utils.logger import get_logger

logger = get_logger("typing_engine")


class TypingEngine:
    """Executes controlled code entry via an InputAdapter with pause/cancel support."""

    def __init__(self, adapter: InputAdapter) -> None:
        self.adapter = adapter

    def run(
        self,
        content: str,
        config: AutomationConfig,
        token: CancellationToken,
        on_progress: Callable[[int, int], None] | None = None,
        on_countdown: Callable[[float], None] | None = None,
    ) -> bool:
        """Execute text entry.

        Returns:
            True if completed fully, False if cancelled before completion.
        """
        normalized = content.replace("\r\n", "\n").replace("\r", "\n")
        if not config.preserve_newlines:
            normalized = normalized.replace("\n", " ")

        total_chars = len(normalized)
        if total_chars == 0:
            return True

        try:
            if not self._wait_initial_delay(config.initial_delay, token, on_countdown):
                return False

            if config.mode == "clipboard":
                return self._run_clipboard(normalized, total_chars, token, on_progress)

            return self._run_keyboard(normalized, config, total_chars, token, on_progress)
        finally:
            self.adapter.cleanup()

    def _wait_initial_delay(
        self,
        delay_seconds: float,
        token: CancellationToken,
        on_countdown: Callable[[float], None] | None,
    ) -> bool:
        """Wait for initial preparation delay in 0.1s increments."""
        remaining = delay_seconds
        while remaining > 0:
            if token.is_cancelled():
                return False
            if not token.wait_if_paused():
                return False
            if on_countdown is not None:
                on_countdown(round(remaining, 1))
            step = min(0.1, remaining)
            if not token.sleep_interruptible(step, step=0.05):
                return False
            remaining -= step

        if on_countdown is not None:
            on_countdown(0.0)
        return True

    def _run_clipboard(
        self,
        text: str,
        total_chars: int,
        token: CancellationToken,
        on_progress: Callable[[int, int], None] | None,
    ) -> bool:
        """Insert the full text via clipboard paste."""
        if token.is_cancelled() or not token.wait_if_paused():
            return False

        self.adapter.paste_text(text)
        if on_progress is not None:
            on_progress(total_chars, total_chars)
        return True

    def _run_keyboard(
        self,
        text: str,
        config: AutomationConfig,
        total_chars: int,
        token: CancellationToken,
        on_progress: Callable[[int, int], None] | None,
    ) -> bool:
        """Send characters one by one with configurable throughput and line delay."""
        char_interval = 1.0 / max(1.0, config.chars_per_second)
        processed = 0
        just_pressed_enter = False

        for char in text:
            if token.is_cancelled() or not token.wait_if_paused():
                return False

            if char == "\n":
                self.adapter.press_enter()
                just_pressed_enter = True
                processed += 1
                if on_progress is not None:
                    on_progress(processed, total_chars)
                if config.line_delay > 0:
                    if not token.sleep_interruptible(config.line_delay):
                        return False
                if not self._maybe_random_pause(char, config, token):
                    return False
                continue

            if just_pressed_enter:
                if config.auto_indent_compensation:
                    self.adapter.clear_auto_indent()
                just_pressed_enter = False

            if char == "\t":
                if config.preserve_indentation:
                    self.adapter.press_tab()
                else:
                    self.adapter.type_char("    ")
            elif char == " " and not config.preserve_indentation:
                pass
            else:
                self.adapter.type_char(char)

            processed += 1
            if on_progress is not None:
                on_progress(processed, total_chars)

            if not token.sleep_interruptible(char_interval):
                return False

            if not self._maybe_random_pause(char, config, token):
                return False

        return True

    @staticmethod
    def _maybe_random_pause(
        char: str,
        config: AutomationConfig,
        token: CancellationToken,
    ) -> bool:
        """Optionally pause briefly at natural boundaries without changing focus."""
        if not config.random_pause_enabled:
            return True
        if char not in (" ", "\n", ":", ";", "{", "}"):
            return True
        if random.random() > config.random_pause_chance:
            return True
        duration = random.uniform(config.random_pause_min, config.random_pause_max)
        return token.sleep_interruptible(duration)
