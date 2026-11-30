"""File import dialog helper for supported source-code extensions."""

from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QWidget

from utils.file_utils import SUPPORTED_EXTENSIONS


def open_import_file_dialog(parent: QWidget | None = None) -> Path | None:
    """Open a native file dialog filtered to supported KeyFlow extensions."""
    exts = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS))
    file_filter = f"Supported Source Files ({exts});;All Files (*.*)"
    selected_path, _ = QFileDialog.getOpenFileName(
        parent,
        "Import Source Code File",
        str(Path.home()),
        file_filter,
    )
    if not selected_path:
        return None
    return Path(selected_path)
