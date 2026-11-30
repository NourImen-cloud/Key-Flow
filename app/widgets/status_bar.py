"""Custom status bar showing session state, document stats, and activity."""

from PySide6.QtWidgets import QLabel, QStatusBar


class KeyFlowStatusBar(QStatusBar):
    """Application status bar with state, document stats, and activity indicator."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.state_label = QLabel("IDLE")
        self.doc_label = QLabel("No code loaded")
        self.activity_label = QLabel("User-controlled session")

        self.addWidget(self.state_label)
        self.addPermanentWidget(self.doc_label)
        self.addPermanentWidget(self.activity_label)

    def set_state(self, state: str, active: bool = False, show_indicator: bool = True) -> None:
        self.state_label.setText(f"Session: {state}")
        if active and show_indicator:
            self.activity_label.setText("● Automation active · User-controlled session")
        else:
            self.activity_label.setText("User-controlled session")

    def set_document_stats(self, file_name: str, language: str, chars: int, lines: int) -> None:
        if chars == 0 and lines == 0 and file_name == "None":
            self.doc_label.setText("No code loaded")
        else:
            self.doc_label.setText(f"{file_name} · {language} · {lines} lines · {chars} chars")
