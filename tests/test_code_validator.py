"""Unit tests for CodeValidator and AutomationConfig."""

import pytest

from core.automation_config import AutomationConfig
from core.code_manager import CodeDocument
from core.code_validator import CodeValidator


def test_empty_document_rejected():
    validator = CodeValidator()
    doc = CodeDocument(content="   \n  ", language="python", source_type="paste")
    result = validator.validate_document(doc)
    assert not result.is_valid
    assert any("empty" in err.lower() for err in result.errors)


def test_valid_document_passes():
    validator = CodeValidator()
    doc = CodeDocument(content="x = 42\n", language="python", source_type="paste")
    result = validator.validate_document(doc)
    assert result.is_valid
    assert result.errors == []


def test_invalid_automation_config_rejected():
    with pytest.raises(ValueError):
        AutomationConfig(mode="invalid_mode")

    with pytest.raises(ValueError):
        AutomationConfig(initial_delay=-1.0)

    with pytest.raises(ValueError):
        AutomationConfig(chars_per_second=0.0)
