"""Background QObject worker for running TypingEngine off the Qt main thread."""

from PySide6.QtCore import QObject, Signal, Slot

from automation.cancellation import CancellationToken
from automation.input_adapter import InputAdapter, PynputInputAdapter
from automation.typing_engine import TypingEngine
from core.automation_config import AutomationConfig
from utils.logger import get_logger

logger = get_logger("typing_worker")


class TypingWorker(QObject):
    """Runs TypingEngine on a QThread and emits Qt signals for UI updates."""

    started = Signal()
    countdown = Signal(float)
    progress = Signal(int, int)
    paused = Signal()
    resumed = Signal()
    completed = Signal()
    cancelled = Signal()
    failed = Signal(str)

    def __init__(
        self,
        content: str,
        config: AutomationConfig,
        adapter: InputAdapter | None = None,
    ) -> None:
        super().__init__()
        self._content = content
        self._config = config
        self._adapter = adapter
        self._token = CancellationToken()

    @Slot()
    def run(self) -> None:
        """Execute the automation task inside the worker QThread."""
        self.started.emit()
        try:
            adapter = self._adapter or PynputInputAdapter()
            engine = TypingEngine(adapter)
            finished = engine.run(
                content=self._content,
                config=self._config,
                token=self._token,
                on_progress=self.progress.emit,
                on_countdown=self.countdown.emit,
            )
            if finished:
                self.completed.emit()
            else:
                self.cancelled.emit()
        except Exception as exc:
            logger.exception("TypingWorker failed with an unexpected error.")
            self.failed.emit(str(exc))

    def pause(self) -> None:
        """Pause the active typing operation."""
        self._token.pause()
        self.paused.emit()

    def resume(self) -> None:
        """Resume a paused typing operation."""
        self._token.resume()
        self.resumed.emit()

    def cancel(self) -> None:
        """Request cooperative cancellation of the worker."""
        self._token.cancel()
