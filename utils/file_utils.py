"""File system utilities for validating and reading supported source files."""

from pathlib import Path

EXTENSION_LANGUAGE_MAP: dict[str, str] = {
    ".py": "python",
    ".cpp": "cpp",
    ".c": "c",
    ".java": "java",
    ".js": "javascript",
    ".ts": "typescript",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".sql": "sql",
    ".txt": "text",
}

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(EXTENSION_LANGUAGE_MAP.keys())
DEFAULT_MAX_FILE_SIZE_BYTES: int = 2 * 1024 * 1024  # 2 MB


class FileImportError(Exception):
    """Raised when a file cannot be safely imported."""


def detect_language_from_extension(file_path: Path) -> str:
    """Return the language identifier for a supported file extension."""
    return EXTENSION_LANGUAGE_MAP.get(file_path.suffix.lower(), "text")


def read_source_file(
    file_path: str | Path,
    max_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> tuple[str, str, Path]:
    """Validate and read a UTF-8 source file without executing it.

    Returns:
        A tuple of (content, language, resolved_path).
    """
    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileImportError(f"File not found: {path}")

    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        supported_list = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise FileImportError(
            f"Unsupported file extension '{suffix}'. Supported: {supported_list}"
        )

    size_bytes = path.stat().st_size
    if size_bytes > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        raise FileImportError(
            f"File exceeds the {max_mb:.1f} MB limit ({size_bytes} bytes)."
        )

    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise FileImportError(
            f"File is not valid UTF-8 text: {exc.reason}"
        ) from exc
    except OSError as exc:
        raise FileImportError(f"Unable to read file: {exc}") from exc

    language = detect_language_from_extension(path)
    return content, language, path.resolve()
