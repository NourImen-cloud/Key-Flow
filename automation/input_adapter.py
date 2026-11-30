"""Input adapter abstraction and Windows/pynput + mock implementations."""

from abc import ABC, abstractmethod
import time

from utils.logger import get_logger

logger = get_logger("input_adapter")


class InputAdapterError(Exception):
    """Raised when the underlying OS input adapter fails."""


class InputAdapter(ABC):
    """Abstract interface for controlled text entry into a target editor."""

    @abstractmethod
    def type_char(self, char: str) -> None:
        """Send a single character."""

    @abstractmethod
    def press_enter(self) -> None:
        """Send a newline / Enter key."""

    @abstractmethod
    def press_tab(self) -> None:
        """Send a Tab key."""

    @abstractmethod
    def clear_auto_indent(self) -> None:
        """Clear any auto-inserted leading whitespace on the current line."""

    @abstractmethod
    def paste_text(self, text: str) -> None:
        """Insert text directly via clipboard paste."""

    @abstractmethod
    def cleanup(self) -> None:
        """Release any held keys or OS resources."""


class PynputInputAdapter(InputAdapter):
    """Concrete input adapter using pynput and pyperclip."""

    def __init__(self) -> None:
        try:
            from pynput.keyboard import Controller, Key
        except Exception as exc:  # pragma: no cover - environment dependent
            raise InputAdapterError(f"Failed to initialize pynput keyboard controller: {exc}") from exc

        self._Controller = Controller
        self._Key = Key
        self._controller = Controller()

    def type_char(self, char: str) -> None:
        try:
            self._controller.type(char)
        except Exception as exc:
            raise InputAdapterError(f"Keyboard typing failed: {exc}") from exc

    def press_enter(self) -> None:
        try:
            self._controller.press(self._Key.enter)
            self._controller.release(self._Key.enter)
        except Exception as exc:
            raise InputAdapterError(f"Failed to send Enter key: {exc}") from exc

    def press_tab(self) -> None:
        try:
            self._controller.press(self._Key.tab)
            self._controller.release(self._Key.tab)
        except Exception as exc:
            raise InputAdapterError(f"Failed to send Tab key: {exc}") from exc

    def clear_auto_indent(self) -> None:
        """Select from cursor to start of line (Shift+Home) and delete."""
        try:
            with self._controller.pressed(self._Key.shift):
                self._controller.press(self._Key.home)
                self._controller.release(self._Key.home)
            self._controller.press(self._Key.backspace)
            self._controller.release(self._Key.backspace)
        except Exception as exc:
            raise InputAdapterError(f"Failed to clear auto-indentation: {exc}") from exc

    def paste_text(self, text: str) -> None:
        """Copy text to clipboard, send Ctrl+V, and restore previous clipboard when possible."""
        try:
            import pyperclip
        except Exception as exc:
            raise InputAdapterError(f"Clipboard module unavailable: {exc}") from exc

        previous_clipboard: str | None = None
        try:
            previous_clipboard = pyperclip.paste()
        except Exception:
            previous_clipboard = None

        try:
            pyperclip.copy(text)
            time.sleep(0.05)
            with self._controller.pressed(self._Key.ctrl):
                self._controller.press("v")
                self._controller.release("v")
            time.sleep(0.1)
        except Exception as exc:
            raise InputAdapterError(f"Clipboard paste failed: {exc}") from exc
        finally:
            if previous_clipboard is not None:
                try:
                    pyperclip.copy(previous_clipboard)
                except Exception:
                    logger.debug("Could not restore previous clipboard contents.")

    def cleanup(self) -> None:
        """Ensure modifier keys are released on shutdown or cancellation."""
        for key in (self._Key.shift, self._Key.ctrl, self._Key.alt):
            try:
                self._controller.release(key)
            except Exception:
                pass


class MockInputAdapter(InputAdapter):
    """In-memory input adapter for deterministic unit and integration tests."""

    def __init__(self, fail_at_index: int | None = None) -> None:
        self.buffer: list[str] = []
        self.fail_at_index = fail_at_index
        self.cleaned_up = False
        self.paste_calls = 0

    @property
    def output(self) -> str:
        return "".join(self.buffer)

    def _check_failure(self) -> None:
        if self.fail_at_index is not None and len(self.buffer) >= self.fail_at_index:
            raise InputAdapterError("Simulated target application failure.")

    def type_char(self, char: str) -> None:
        self._check_failure()
        self.buffer.append(char)

    def press_enter(self) -> None:
        self._check_failure()
        self.buffer.append("\n")

    def press_tab(self) -> None:
        self._check_failure()
        self.buffer.append("\t")

    def clear_auto_indent(self) -> None:
        # Remove trailing spaces/tabs after the last newline
        while self.buffer and self.buffer[-1] in (" ", "\t"):
            self.buffer.pop()

    def paste_text(self, text: str) -> None:
        self._check_failure()
        self.paste_calls += 1
        self.buffer.append(text)

    def cleanup(self) -> None:
        self.cleaned_up = True
