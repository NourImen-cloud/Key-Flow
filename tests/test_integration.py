"""Integration tests covering end-to-end KeyFlow workflows."""

from automation.cancellation import CancellationToken
from automation.input_adapter import InputAdapterError, MockInputAdapter
from automation.typing_engine import TypingEngine
from core.automation_config import AutomationConfig
from core.code_manager import CodeManager
from core.code_validator import CodeValidator
from core.session_manager import SessionManager
from core.session_state import SessionState


def test_integration_paste_workflow():
    code_mgr = CodeManager()
    validator = CodeValidator()
    session_mgr = SessionManager(validator=validator)
    adapter = MockInputAdapter()
    engine = TypingEngine(adapter)

    source = "def hello():\n    print('KeyFlow')\n"
    doc = code_mgr.load_from_paste(source, language="python")
    config = AutomationConfig(mode="keyboard", chars_per_second=500.0, initial_delay=0.0)

    session_mgr.load_session_inputs(doc, config)
    assert session_mgr.state == SessionState.READY

    session_mgr.start()
    assert session_mgr.state == SessionState.RUNNING

    token = CancellationToken()
    completed = engine.run(
        doc.content,
        config,
        token,
        on_progress=lambda p, _t: session_mgr.update_progress(p),
    )
    assert completed is True
    session_mgr.complete()
    assert session_mgr.state == SessionState.COMPLETED
    assert adapter.output == source


def test_integration_file_workflow(tmp_path):
    file_path = tmp_path / "sample.py"
    source = "for i in range(3):\n    print(i)\n"
    file_path.write_text(source, encoding="utf-8")

    code_mgr = CodeManager()
    session_mgr = SessionManager()
    adapter = MockInputAdapter()
    engine = TypingEngine(adapter)

    doc = code_mgr.load_from_file(file_path)
    config = AutomationConfig(mode="clipboard", initial_delay=0.0)
    session_mgr.load_session_inputs(doc, config)
    session_mgr.start()

    completed = engine.run(doc.content, config, CancellationToken())
    assert completed is True
    session_mgr.complete()
    assert session_mgr.state == SessionState.COMPLETED
    assert adapter.output == source


def test_integration_error_workflow():
    code_mgr = CodeManager()
    session_mgr = SessionManager()
    adapter = MockInputAdapter(fail_at_index=3)
    engine = TypingEngine(adapter)

    doc = code_mgr.load_from_paste("abcdef", language="python")
    config = AutomationConfig(mode="keyboard", chars_per_second=500.0, initial_delay=0.0)
    session_mgr.load_session_inputs(doc, config)
    session_mgr.start()

    try:
        engine.run(doc.content, config, CancellationToken())
    except InputAdapterError as exc:
        session_mgr.fail(str(exc))

    assert session_mgr.state == SessionState.ERROR
    assert "Simulated target application failure" in (session_mgr.current_session.error_message or "")
