"""Unit tests for CodeManager and file import validation."""

import pytest

from core.code_manager import CodeManager
from utils.file_utils import FileImportError


def test_paste_preserves_exact_content():
    mgr = CodeManager()
    sample = "def add(a, b):\n    return a + b\n"
    doc = mgr.load_from_paste(sample, language="python")

    assert doc.content == sample
    assert doc.language == "python"
    assert doc.source_type == "paste"
    assert doc.character_count == len(sample)
    assert doc.line_count == 2


def test_file_import_works(tmp_path):
    file_path = tmp_path / "example.py"
    content = "print('hello')\nprint('world')\n"
    file_path.write_text(content, encoding="utf-8")

    mgr = CodeManager()
    doc = mgr.load_from_file(file_path)

    assert doc.content == content
    assert doc.language == "python"
    assert doc.source_type == "file"
    assert doc.file_path == file_path.resolve()


def test_unsupported_extension_rejected(tmp_path):
    bad_file = tmp_path / "binary.exe"
    bad_file.write_text("not allowed", encoding="utf-8")

    mgr = CodeManager()
    with pytest.raises(FileImportError, match="Unsupported file extension"):
        mgr.load_from_file(bad_file)


def test_missing_file_rejected(tmp_path):
    mgr = CodeManager()
    with pytest.raises(FileImportError, match="File not found"):
        mgr.load_from_file(tmp_path / "missing.py")


def test_oversized_file_rejected(tmp_path):
    big_file = tmp_path / "big.py"
    big_file.write_bytes(b"a" * (2 * 1024 * 1024 + 10))

    mgr = CodeManager()
    with pytest.raises(FileImportError, match="exceeds"):
        mgr.load_from_file(big_file, max_size_mb=2)


def test_invalid_utf8_rejected(tmp_path):
    bad_utf8 = tmp_path / "bad.py"
    bad_utf8.write_bytes(b"\xff\xfe\x00\x00")

    mgr = CodeManager()
    with pytest.raises(FileImportError, match="UTF-8"):
        mgr.load_from_file(bad_utf8)


def test_clear_resets_stats():
    mgr = CodeManager()
    mgr.load_from_paste("x = 1")
    mgr.clear()
    stats = mgr.get_stats()
    assert stats["characters"] == 0
    assert stats["lines"] == 0
    assert mgr.get_document() is None
