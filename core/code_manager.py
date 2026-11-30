"""Code document model and input management for paste and file import."""

from dataclasses import dataclass
from pathlib import Path

from utils.file_utils import DEFAULT_MAX_FILE_SIZE_BYTES, read_source_file
from utils.logger import get_logger

logger = get_logger("code_manager")


@dataclass
class CodeDocument:
    """Represents a loaded code snippet or imported source file."""

    content: str
    language: str = "python"
    source_type: str = "paste"
    file_path: Path | None = None

    @property
    def character_count(self) -> int:
        """Return total number of characters in the document."""
        return len(self.content)

    @property
    def line_count(self) -> int:
        """Return total number of lines in the document."""
        if not self.content:
            return 0
        return len(self.content.splitlines())

    @property
    def file_name(self) -> str:
        """Return the file name for imported files or a label for pasted code."""
        if self.file_path is not None:
            return self.file_path.name
        return "Untitled (Pasted)"


class CodeManager:
    """Manages loading, editing, clearing, and inspecting the active CodeDocument."""

    def __init__(self) -> None:
        self._document: CodeDocument | None = None

    def load_from_paste(self, content: str, language: str = "python") -> CodeDocument:
        """Create and store a CodeDocument from pasted or typed editor content."""
        doc = CodeDocument(
            content=content,
            language=language.strip().lower() or "text",
            source_type="paste",
            file_path=None,
        )
        self._document = doc
        logger.info("Loaded pasted code (%d chars, %d lines, lang=%s)", doc.character_count, doc.line_count, doc.language)
        return doc

    def load_from_file(
        self,
        file_path: str | Path,
        max_size_mb: int = 2,
    ) -> CodeDocument:
        """Read, validate, and store a CodeDocument from a local source file."""
        max_bytes = max(1, max_size_mb) * 1024 * 1024 if max_size_mb else DEFAULT_MAX_FILE_SIZE_BYTES
        content, language, resolved_path = read_source_file(file_path, max_size_bytes=max_bytes)
        doc = CodeDocument(
            content=content,
            language=language,
            source_type="file",
            file_path=resolved_path,
        )
        self._document = doc
        logger.info(
            "Imported file '%s' (%d chars, %d lines, lang=%s)",
            resolved_path.name,
            doc.character_count,
            doc.line_count,
            doc.language,
        )
        return doc

    def update_content(self, content: str, language: str | None = None) -> CodeDocument:
        """Update the content of the current document or create a pasted one."""
        if self._document is None:
            return self.load_from_paste(content, language=language or "python")

        self._document = CodeDocument(
            content=content,
            language=(language or self._document.language),
            source_type=self._document.source_type,
            file_path=self._document.file_path,
        )
        return self._document

    def clear(self) -> None:
        """Clear the active CodeDocument."""
        self._document = None
        logger.info("Cleared active code document.")

    def get_document(self) -> CodeDocument | None:
        """Return the current CodeDocument if one is loaded."""
        return self._document

    def get_stats(self) -> dict[str, int | str]:
        """Return summary statistics for the current document."""
        if self._document is None:
            return {
                "characters": 0,
                "lines": 0,
                "language": "none",
                "file_name": "None",
                "source_type": "none",
            }
        return {
            "characters": self._document.character_count,
            "lines": self._document.line_count,
            "language": self._document.language,
            "file_name": self._document.file_name,
            "source_type": self._document.source_type,
        }
