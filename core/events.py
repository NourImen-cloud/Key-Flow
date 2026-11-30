"""Lightweight event definitions for internal KeyFlow notifications."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class SessionEvent:
    """Represents a state change or progress event emitted by SessionManager."""

    event_type: str
    session_id: str
    state: str
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
