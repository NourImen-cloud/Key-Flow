"""Unit tests for TypingEngine, pause/resume, cancellation, and text integrity."""

from pathlib import Path
import threading
import time

from automation.cancellation import CancellationToken
from automation.input_adapter import InputAdapterError, MockInputAdapter
from automation.typing_engine import TypingEngine
from core.automation_config import AutomationConfig


def test_clipboard_mode_preserves_exact_content():
    adapter = MockInputAdapter()
    engine = TypingEngine(adapter)
    token = CancellationToken()
    config = AutomationConfig(mode="clipboard", initial_delay=0.0)
    sample = "def greet():\n    return 'hi'\n"

    finished = engine.run(sample, config, token)
    assert finished is True
    assert adapter.output == sample
    assert adapter.paste_calls == 1
    assert adapter.cleaned_up is True


def test_keyboard_mode_preserves_test_datasets():
    test_data_dir = Path(__file__).resolve().parent.parent / "test_data"
    for dataset in test_data_dir.glob("*.py"):
        original = dataset.read_text(encoding="utf-8")
        adapter = MockInputAdapter()
        engine = TypingEngine(adapter)
        token = CancellationToken()
        config = AutomationConfig(
            mode="keyboard",
            chars_per_second=500.0,
            initial_delay=0.0,
            line_delay=0.0,
        )
        finished = engine.run(original, config, token)
        assert finished is True
        assert adapter.output == original, f"Mismatch in {dataset.name}"


def test_pause_and_stop_during_typing():
    adapter = MockInputAdapter()
    engine = TypingEngine(adapter)
    token = CancellationToken()
    config = AutomationConfig(mode="keyboard", chars_per_second=100.0, initial_delay=0.0)
    text = "a" * 200

    result_holder = []

    def target():
        result_holder.append(engine.run(text, config, token))

    thread = threading.Thread(target=target)
    thread.start()

    time.sleep(0.05)
    token.pause()
    paused_len = len(adapter.output)
    time.sleep(0.08)
    assert len(adapter.output) == paused_len  # Did not advance while paused

    token.resume()
    time.sleep(0.05)
    assert len(adapter.output) > paused_len

    token.cancel()
    thread.join(timeout=2.0)
    assert result_holder == [False]
    assert adapter.cleaned_up is True


def test_adapter_error_propagates_and_cleans_up():
    adapter = MockInputAdapter(fail_at_index=5)
    engine = TypingEngine(adapter)
    token = CancellationToken()
    config = AutomationConfig(mode="keyboard", chars_per_second=500.0, initial_delay=0.0)

    try:
        engine.run("1234567890", config, token)
        assert False, "Expected InputAdapterError"
    except InputAdapterError:
        assert adapter.cleaned_up is True


def test_random_pause_preserves_content_and_pauses():
    adapter = MockInputAdapter()
    engine = TypingEngine(adapter)
    token = CancellationToken()
    config = AutomationConfig(
        mode="keyboard",
        chars_per_second=500.0,
        initial_delay=0.0,
        random_pause_enabled=True,
        random_pause_chance=1.0,
        random_pause_min=0.05,
        random_pause_max=0.06,
    )
    sample = "def f():\n    return 1\n"
    start = time.monotonic()
    finished = engine.run(sample, config, token)
    elapsed = time.monotonic() - start

    assert finished is True
    assert adapter.output == sample
    assert elapsed >= 0.10
