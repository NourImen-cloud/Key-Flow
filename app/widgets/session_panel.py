"""Live session monitoring and control panel widget."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SessionPanel(QWidget):
    """Displays active session status, progress, elapsed time, and controls."""

    pause_clicked = Signal()
    resume_clicked = Signal()
    stop_clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        title = QLabel("Automation Session Monitor")
        title.setObjectName("SectionTitle")
        root.addWidget(title)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 18, 18, 18)
        card_layout.setSpacing(14)

        # Status & countdown row
        top_row = QHBoxLayout()
        self.status_label = QLabel("Status: IDLE")
        self.status_label.setObjectName("StatusBadge")
        self.countdown_label = QLabel("")
        top_row.addWidget(self.status_label)
        top_row.addStretch()
        top_row.addWidget(self.countdown_label)
        card_layout.addLayout(top_row)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        card_layout.addWidget(self.progress_bar)

        # Metrics grid
        grid = QGridLayout()
        self.session_id_value = QLabel("—")
        self.processed_value = QLabel("0 / 0")
        self.elapsed_value = QLabel("0.0 s")
        self.error_value = QLabel("None")
        self.error_value.setWordWrap(True)

        grid.addWidget(QLabel("Session ID:"), 0, 0)
        grid.addWidget(self.session_id_value, 0, 1)
        grid.addWidget(QLabel("Characters:"), 1, 0)
        grid.addWidget(self.processed_value, 1, 1)
        grid.addWidget(QLabel("Elapsed Time:"), 2, 0)
        grid.addWidget(self.elapsed_value, 2, 1)
        grid.addWidget(QLabel("Error / Notice:"), 3, 0)
        grid.addWidget(self.error_value, 3, 1)
        card_layout.addLayout(grid)

        # Controls
        controls = QHBoxLayout()
        self.pause_btn = QPushButton("Pause")
        self.resume_btn = QPushButton("Resume")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("DangerButton")

        self.pause_btn.setEnabled(False)
        self.resume_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)

        controls.addWidget(self.pause_btn)
        controls.addWidget(self.resume_btn)
        controls.addWidget(self.stop_btn)
        controls.addStretch()
        card_layout.addLayout(controls)

        root.addWidget(card)
        root.addStretch()

        self.pause_btn.clicked.connect(self.pause_clicked.emit)
        self.resume_btn.clicked.connect(self.resume_clicked.emit)
        self.stop_btn.clicked.connect(self.stop_clicked.emit)

    def update_state(
        self,
        state: str,
        session_id: str = "—",
        processed: int = 0,
        total: int = 0,
        elapsed: float = 0.0,
        error_message: str | None = None,
    ) -> None:
        """Update session monitor UI fields and button states."""
        self.status_label.setText(f"Status: {state}")
        self.session_id_value.setText(session_id)
        self.processed_value.setText(f"{processed} / {total}")
        self.elapsed_value.setText(f"{elapsed:.1f} s")
        self.error_value.setText(error_message or "None")

        pct = int((processed / total) * 100) if total > 0 else 0
        self.progress_bar.setValue(min(100, max(0, pct)))

        self.pause_btn.setEnabled(state == "RUNNING")
        self.resume_btn.setEnabled(state == "PAUSED")
        self.stop_btn.setEnabled(state in ("RUNNING", "PAUSED"))

    def set_countdown(self, seconds_left: float) -> None:
        """Show or clear the initial preparation delay countdown."""
        if seconds_left > 0:
            self.countdown_label.setText(f"Starting in {seconds_left:.1f} s — focus target editor")
        else:
            self.countdown_label.setText("")
