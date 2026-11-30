"""Unit tests for SessionManager and SessionState transitions."""

import pytest

from core.automation_config import AutomationConfig
from core.code_manager import CodeDocument
from core.session_manager import SessionManager
from core.session_state import InvalidStateTransitionError, SessionState


def _sample_inputs():
    doc = CodeDocument(content="print('ok')", language="python", source_type="paste")
    cfg = AutomationConfig(mode="clipboard", initial_delay=0.0)
    return doc, cfg


def test_valid_lifecycle_transitions():
    mgr = SessionManager()
    assert mgr.state == SessionState.IDLE

    doc, cfg = _sample_inputs()
    mgr.load_session_inputs(doc, cfg)
    assert mgr.state == SessionState.READY

    mgr.start()
    assert mgr.state == SessionState.RUNNING

    mgr.pause()
    assert mgr.state == SessionState.PAUSED

    mgr.resume()
    assert mgr.state == SessionState.RUNNING

    mgr.complete()
    assert mgr.state == SessionState.COMPLETED


def test_duplicate_session_prevented():
    mgr = SessionManager()
    doc, cfg = _sample_inputs()
    mgr.load_session_inputs(doc, cfg)
    mgr.start()

    with pytest.raises(InvalidStateTransitionError):
        mgr.start()

    with pytest.raises(RuntimeError):
        mgr.load_session_inputs(doc, cfg)


def test_cannot_pause_when_idle():
    mgr = SessionManager()
    with pytest.raises(InvalidStateTransitionError):
        mgr.pause()
