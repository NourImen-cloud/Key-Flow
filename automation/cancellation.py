"""Thread-safe cooperative pause and cancellation primitives."""

import threading
import time


class CancellationToken:
    """Coordinates cooperative pause, resume, and stop across threads."""

    def __init__(self) -> None:
        self._cancel_event = threading.Event()
        self._resume_event = threading.Event()
        self._resume_event.set()  # Not paused initially

    def cancel(self) -> None:
        """Request immediate cooperative cancellation."""
        self._cancel_event.set()
        self._resume_event.set()  # Unblock any paused waiter

    def is_cancelled(self) -> bool:
        """Return True if cancellation has been requested."""
        return self._cancel_event.is_set()

    def pause(self) -> None:
        """Pause execution until resume() or cancel() is called."""
        if not self._cancel_event.is_set():
            self._resume_event.clear()

    def resume(self) -> None:
        """Resume execution if currently paused."""
        self._resume_event.set()

    def is_paused(self) -> bool:
        """Return True if currently paused and not cancelled."""
        return not self._resume_event.is_set() and not self._cancel_event.is_set()

    def wait_if_paused(self, poll_interval: float = 0.05) -> bool:
        """Block while paused. Returns False if cancelled, True otherwise."""
        while not self._resume_event.is_set():
            if self._cancel_event.is_set():
                return False
            self._resume_event.wait(timeout=poll_interval)
        return not self._cancel_event.is_set()

    def sleep_interruptible(self, seconds: float, step: float = 0.05) -> bool:
        """Sleep for `seconds` while checking for pause/cancellation.

        Returns False if cancelled before the duration elapsed.
        """
        if seconds <= 0:
            return self.wait_if_paused()

        deadline = time.monotonic() + seconds
        while True:
            if self._cancel_event.is_set():
                return False
            if not self.wait_if_paused():
                return False
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return True
            if self._cancel_event.wait(timeout=min(step, remaining)):
                return False
