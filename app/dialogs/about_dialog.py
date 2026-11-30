"""About dialog displaying KeyFlow version, stack, and privacy guarantees."""

from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout


class AboutDialog(QDialog):
    """Informational dialog for KeyFlow MVP."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About KeyFlow")
        self.setMinimumWidth(420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel("KeyFlow v1.0")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        desc = QLabel(
            "A desktop application for controlled, user-approved code-entry automation.\n\n"
            "Technology Stack:\n"
            "• Python 3.12\n"
            "• PySide6 (Qt for Python)\n"
            "• pynput & pyperclip\n\n"
            "Privacy & Safety:\n"
            "• 100% local execution — no external servers, accounts, or telemetry.\n"
            "• Imported files are never executed automatically.\n"
            "• All automation requires explicit user start and supports immediate stop."
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
