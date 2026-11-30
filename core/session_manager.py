"""Session manager coordinating lifecycle, progress, and validation."""

from dataclasses import dataclass
from datetime import datetime, timezone
import threading
import uuid

from core.automation_config import AutomationConfig
from core.code_manager import CodeDocument
from core.code_validator import CodeValidator
from core.session_state import SessionAction, SessionState, next_state
from utils.logger import get_logger

logger = get_logger("session_manager")


@dataclass
class SessionInfo:
    """Represents one automation session's live state and metrics."""

    session_id: str
    status: SessionState
    total_characters: int
    processed_characters: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_message: str | None = None

    @property
    def elapsed_seconds(self) -> float:
        """Return elapsed seconds since session start."""
        if self.started_at is None:
            return 0.0
        end = self.completed_at or datetime.now(timezone.utc)
        return max(0.0, (end - self.started_at).total_seconds())

    @property
    def progress_percent(self) -> float:
        """Return completion percentage in [0.0, 100.0]."""
        if self.total_characters <= 0:
            return 0.0
        return min(100.0, (self.processed_characters / self.total_characters) * 100.0)


class SessionManager:
    """Coordinates a single active automation session with explicit state checks."""

    def __init__(self, validator: CodeValidator | None = None) -> None:
        self._lock = threading.RLock()
        self._validator = validator or CodeValidator()
        self._state: SessionState = SessionState.IDLE
        self._document: CodeDocument | None = None
        self._config: AutomationConfig | None = None
        self._session: SessionInfo | None = None

    @property
    def state(self) -> SessionState:
        with self._lock:
            return self._state

    @property
    def current_session(self) -> SessionInfo | None:
        with self._lock:
            return self._session

    @property
    def document(self) -> CodeDocument | None:
        with self._lock:
            return self._document

    @property
    def config(self) -> AutomationConfig | None:
        with self._lock:
            return self._config

    def is_active(self) -> bool:
        """Return True when a session is RUNNING or PAUSED."""
        with self._lock:
            return self._state in (SessionState.RUNNING, SessionState.PAUSED)

    def load_session_inputs(
        self,
        document: CodeDocument,
        config: AutomationConfig,
    ) -> SessionInfo:
        """Validate document and config and transition to READY."""
        with self._lock:
            if self.is_active():
                raise RuntimeError("Cannot load new inputs while a session is active.")

            validation = self._validator.validate_session_inputs(document, config)
            if not validation.is_valid:
                raise ValueError("; ".join(validation.errors))

            self._state = next_state(self._state, SessionAction.LOAD_CODE)
            self._document = document
            self._config = config
            self._session = SessionInfo(
                session_id=uuid.uuid4().hex[:8],
                status=self._state,
                total_characters=document.character_count,
                processed_characters=0,
            )
            logger.info(
                "Session %s READY (%d chars, mode=%s)",
                self._session.session_id,
                self._session.total_characters,
                config.mode,
            )
            return self._session

    def start(self) -> SessionInfo:
        """Transition READY -> RUNNING."""
        with self._lock:
            self._state = next_state(self._state, SessionAction.START)
            if self._session is None:
                raise RuntimeError("No prepared session to start.")
            self._session.status = self._state
            self._session.started_at = datetime.now(timezone.utc)
            self._session.completed_at = None
            self._session.error_message = None
            logger.info("Session %s STARTED.", self._session.session_id)
            return self._session

    def pause(self) -> SessionInfo:
        """Transition RUNNING -> PAUSED."""
        with self._lock:
            self._state = next_state(self._state, SessionAction.PAUSE)
            if self._session is not None:
                self._session.status = self._state
                logger.info("Session %s PAUSED.", self._session.session_id)
            return self._session  # type: ignore[return-value]

    def resume(self) -> SessionInfo:
        """Transition PAUSED -> RUNNING."""
        with self._lock:
            self._state = next_state(self._state, SessionAction.RESUME)
            if self._session is not None:
                self._session.status = self._state
                logger.info("Session %s RESUMED.", self._session.session_id)
            return self._session  # type: ignore[return-value]

    def stop(self) -> SessionInfo:
        """Transition RUNNING/PAUSED -> STOPPED."""
        with self._lock:
            self._state = next_state(self._state, SessionAction.STOP)
            if self._session is not None:
                self._session.status = self._state
                self._session.completed_at = datetime.now(timezone.utc)
                logger.info("Session %s STOPPED.", self._session.session_id)
            return self._session  # type: ignore[return-value]

    def complete(self) -> SessionInfo:
        """Transition RUNNING -> COMPLETED."""
        with self._lock:
            self._state = next_state(self._state, SessionAction.FINISH)
            if self._session is not None:
                self._session.status = self._state
                self._session.processed_characters = self._session.total_characters
                self._session.completed_at = datetime.now(timezone.utc)
                logger.info("Session %s COMPLETED.", self._session.session_id)
            return self._session  # type: ignore[return-value]

    def fail(self, error_message: str) -> SessionInfo:
        """Transition an active or ready state -> ERROR."""
        with self._lock:
            self._state = next_state(self._state, SessionAction.FAIL)
            if self._session is not None:
                self._session.status = self._state
                self._session.error_message = error_message
                self._session.completed_at = datetime.now(timezone.utc)
                logger.error("Session %s FAILED: %s", self._session.session_id, error_message)
            return self._session  # type: ignore[return-value]

    def update_progress(self, processed_characters: int) -> None:
        """Update processed character count for the active session."""
        with self._lock:
            if self._session is not None:
                self._session.processed_characters = max(
                    0, min(processed_characters, self._session.total_characters)
                )

    def reset(self) -> None:
        """Reset session manager back to IDLE when no session is active."""
        with self._lock:
            if self.is_active():
                raise RuntimeError("Cannot reset while a session is active.")
            self._state = next_state(self._state, SessionAction.RESET)
            self._document = None
            self._config = None
            self._session = None
