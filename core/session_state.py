"""Explicit session lifecycle states and allowed transitions."""

from enum import Enum


class SessionState(str, Enum):
    """Lifecycle states for a KeyFlow automation session."""

    IDLE = "IDLE"
    READY = "READY"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class SessionAction(str, Enum):
    """Actions that drive state transitions in the session state machine."""

    LOAD_CODE = "load_code"
    START = "start"
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"
    FINISH = "finish"
    FAIL = "fail"
    RESET = "reset"


ALLOWED_TRANSITIONS: dict[tuple[SessionState, SessionAction], SessionState] = {
    (SessionState.IDLE, SessionAction.LOAD_CODE): SessionState.READY,
    (SessionState.IDLE, SessionAction.RESET): SessionState.IDLE,
    (SessionState.READY, SessionAction.LOAD_CODE): SessionState.READY,
    (SessionState.READY, SessionAction.START): SessionState.RUNNING,
    (SessionState.READY, SessionAction.FAIL): SessionState.ERROR,
    (SessionState.READY, SessionAction.RESET): SessionState.IDLE,
    (SessionState.RUNNING, SessionAction.PAUSE): SessionState.PAUSED,
    (SessionState.RUNNING, SessionAction.STOP): SessionState.STOPPED,
    (SessionState.RUNNING, SessionAction.FINISH): SessionState.COMPLETED,
    (SessionState.RUNNING, SessionAction.FAIL): SessionState.ERROR,
    (SessionState.PAUSED, SessionAction.RESUME): SessionState.RUNNING,
    (SessionState.PAUSED, SessionAction.STOP): SessionState.STOPPED,
    (SessionState.PAUSED, SessionAction.FAIL): SessionState.ERROR,
    (SessionState.STOPPED, SessionAction.LOAD_CODE): SessionState.READY,
    (SessionState.STOPPED, SessionAction.RESET): SessionState.IDLE,
    (SessionState.COMPLETED, SessionAction.LOAD_CODE): SessionState.READY,
    (SessionState.COMPLETED, SessionAction.RESET): SessionState.IDLE,
    (SessionState.ERROR, SessionAction.LOAD_CODE): SessionState.READY,
    (SessionState.ERROR, SessionAction.RESET): SessionState.IDLE,
}


class InvalidStateTransitionError(Exception):
    """Raised when an invalid session state transition is attempted."""


def next_state(current: SessionState, action: SessionAction) -> SessionState:
    """Return the next SessionState or raise InvalidStateTransitionError."""
    key = (current, action)
    if key not in ALLOWED_TRANSITIONS:
        raise InvalidStateTransitionError(
            f"Cannot perform '{action.value}' while session is in '{current.value}' state."
        )
    return ALLOWED_TRANSITIONS[key]
