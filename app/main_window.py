"""Main application window for KeyFlow."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from app.widgets.code_editor import CodeEditor
from app.widgets.session_panel import SessionPanel
from app.widgets.settings_panel import SettingsPanel
from app.widgets.status_bar import KeyFlowStatusBar
from utils.file_utils import EXTENSION_LANGUAGE_MAP

DARK_QSS = """
QMainWindow, QWidget {
    background-color: #111318;
    color: #E6EDF3;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
#Sidebar {
    background-color: #161920;
    border-right: 1px solid #262B36;
}
#BrandTitle {
    font-size: 18px;
    font-weight: 700;
    color: #79C0FF;
    padding: 8px 4px;
}
#SectionTitle {
    font-size: 16px;
    font-weight: 600;
    color: #F0F6FC;
}
#NavButton {
    text-align: left;
    padding: 10px 14px;
    border-radius: 6px;
    background-color: transparent;
    color: #9BA3B4;
    border: none;
}
#NavButton:hover {
    background-color: #212631;
    color: #FFFFFF;
}
#NavButton[active="true"] {
    background-color: #1F6FEB;
    color: #FFFFFF;
    font-weight: 600;
}
QPlainTextEdit {
    background-color: #0D1117;
    color: #E6EDF3;
    border: 1px solid #262B36;
    border-radius: 6px;
    padding: 6px;
}
QPushButton {
    background-color: #21262D;
    color: #E6EDF3;
    border: 1px solid #30363D;
    border-radius: 6px;
    padding: 7px 14px;
}
QPushButton:hover:enabled {
    background-color: #30363D;
}
QPushButton:disabled {
    color: #5C6370;
    border-color: #21262D;
}
#PrimaryButton {
    background-color: #238636;
    border-color: #2EA043;
    color: #FFFFFF;
    font-weight: 600;
}
#PrimaryButton:hover:enabled {
    background-color: #2EA043;
}
#DangerButton {
    background-color: #B62324;
    border-color: #DA3633;
    color: #FFFFFF;
    font-weight: 600;
}
#DangerButton:hover:enabled {
    background-color: #DA3633;
}
#Card, QGroupBox {
    background-color: #161920;
    border: 1px solid #262B36;
    border-radius: 8px;
}
QGroupBox {
    margin-top: 10px;
    padding-top: 14px;
    font-weight: 600;
}
QComboBox, QDoubleSpinBox {
    background-color: #0D1117;
    border: 1px solid #30363D;
    border-radius: 5px;
    padding: 5px 8px;
}
QProgressBar {
    background-color: #0D1117;
    border: 1px solid #30363D;
    border-radius: 6px;
    text-align: center;
    height: 18px;
}
QProgressBar::chunk {
    background-color: #1F6FEB;
    border-radius: 5px;
}
#StatusBadge {
    font-weight: 700;
    color: #79C0FF;
}
"""

LIGHT_QSS = """
QMainWindow, QWidget {
    background-color: #F6F8FA;
    color: #1F2328;
    font-family: "Segoe UI", sans-serif;
    font-size: 13px;
}
#Sidebar {
    background-color: #FFFFFF;
    border-right: 1px solid #D0D7DE;
}
#BrandTitle {
    font-size: 18px;
    font-weight: 700;
    color: #0969DA;
    padding: 8px 4px;
}
#SectionTitle {
    font-size: 16px;
    font-weight: 600;
    color: #1F2328;
}
#NavButton {
    text-align: left;
    padding: 10px 14px;
    border-radius: 6px;
    background-color: transparent;
    color: #57606A;
    border: none;
}
#NavButton:hover {
    background-color: #EAECEF;
    color: #1F2328;
}
#NavButton[active="true"] {
    background-color: #0969DA;
    color: #FFFFFF;
    font-weight: 600;
}
QPlainTextEdit {
    background-color: #FFFFFF;
    color: #1F2328;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    padding: 6px;
}
QPushButton {
    background-color: #FFFFFF;
    color: #1F2328;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    padding: 7px 14px;
}
QPushButton:hover:enabled {
    background-color: #F3F4F6;
}
QPushButton:disabled {
    color: #8C959F;
}
#PrimaryButton {
    background-color: #1F883D;
    border-color: #1A7F37;
    color: #FFFFFF;
    font-weight: 600;
}
#DangerButton {
    background-color: #CF222E;
    border-color: #A40E26;
    color: #FFFFFF;
    font-weight: 600;
}
#Card, QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
    border-radius: 8px;
}
QGroupBox {
    margin-top: 10px;
    padding-top: 14px;
    font-weight: 600;
}
"""


class MainWindow(QMainWindow):
    """Primary desktop window with sidebar navigation and stacked views."""

    close_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("KeyFlow — Controlled Code Entry")
        self.resize(1080, 720)
        self._app_icon = self._create_app_icon()
        self.setWindowIcon(self._app_icon)
        self._build_ui()
        self._build_tray_icon()
        self.apply_theme("dark")

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(200)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 16, 12, 16)
        side_layout.setSpacing(6)

        brand = QLabel("KeyFlow")
        brand.setObjectName("BrandTitle")
        side_layout.addWidget(brand)

        workspace_lbl = QLabel("WORKSPACE")
        workspace_lbl.setStyleSheet("color: #6E7681; font-size: 11px; padding: 8px 4px 2px 4px;")
        side_layout.addWidget(workspace_lbl)

        self.nav_editor_btn = self._make_nav_button("Editor", active=True)
        self.nav_settings_btn = self._make_nav_button("Settings")
        self.nav_sessions_btn = self._make_nav_button("Sessions")
        self.hide_tray_btn = self._make_nav_button("Hide to Tray")
        self.nav_about_btn = self._make_nav_button("About")

        side_layout.addWidget(self.nav_editor_btn)
        side_layout.addWidget(self.nav_settings_btn)
        side_layout.addWidget(self.nav_sessions_btn)
        side_layout.addStretch()
        side_layout.addWidget(self.hide_tray_btn)
        side_layout.addWidget(self.nav_about_btn)

        main_layout.addWidget(sidebar)

        # Stacked content area
        self.stack = QStackedWidget()
        self.editor_page = self._build_editor_page()
        self.settings_panel = SettingsPanel()
        self.session_panel = SessionPanel()

        self.stack.addWidget(self.editor_page)
        self.stack.addWidget(self.settings_panel)
        self.stack.addWidget(self.session_panel)
        main_layout.addWidget(self.stack, stretch=1)

        self.status_bar = KeyFlowStatusBar()
        self.setStatusBar(self.status_bar)

        self.nav_editor_btn.clicked.connect(lambda: self.switch_page(0))
        self.nav_settings_btn.clicked.connect(lambda: self.switch_page(1))
        self.nav_sessions_btn.clicked.connect(lambda: self.switch_page(2))
        self.hide_tray_btn.clicked.connect(self.hide_to_tray)

    @staticmethod
    def _create_app_icon() -> QIcon:
        """Create a crisp in-memory KF icon for the window and system tray."""
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#1F6FEB"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(2, 2, 60, 60, 14, 14)
        painter.setPen(QColor("#FFFFFF"))
        painter.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "KF")
        painter.end()
        return QIcon(pixmap)

    def _build_tray_icon(self) -> None:
        """Initialize the system tray icon and context menu."""
        self.tray_icon = QSystemTrayIcon(self._app_icon, self)
        self.tray_icon.setToolTip("KeyFlow — IDLE")

        tray_menu = QMenu(self)
        self.tray_show_action = QAction("Show KeyFlow", self)
        self.tray_pause_action = QAction("Pause", self)
        self.tray_stop_action = QAction("Stop", self)
        self.tray_quit_action = QAction("Quit", self)

        self.tray_pause_action.setEnabled(False)
        self.tray_stop_action.setEnabled(False)

        tray_menu.addAction(self.tray_show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(self.tray_pause_action)
        tray_menu.addAction(self.tray_stop_action)
        tray_menu.addSeparator()
        tray_menu.addAction(self.tray_quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_show_action.triggered.connect(self.restore_from_tray)
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.DoubleClick,
            QSystemTrayIcon.ActivationReason.Trigger,
        ):
            self.restore_from_tray()

    def hide_to_tray(self) -> None:
        """Hide the main window from the taskbar into the system tray."""
        self.hide()

    def restore_from_tray(self) -> None:
        """Restore and focus the main window from the system tray."""
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _make_nav_button(self, text: str, active: bool = False) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("NavButton")
        btn.setProperty("active", active)
        return btn

    def _build_editor_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header & actions
        header = QHBoxLayout()
        title = QLabel("Code Workspace")
        title.setObjectName("SectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.language_combo = QComboBox()
        for lang in sorted(set(EXTENSION_LANGUAGE_MAP.values())):
            self.language_combo.addItem(lang, lang)
        header.addWidget(QLabel("Language:"))
        header.addWidget(self.language_combo)

        self.paste_btn = QPushButton("Paste Code")
        self.import_btn = QPushButton("Import File")
        self.select_all_btn = QPushButton("Select All")
        self.clear_btn = QPushButton("Clear")

        header.addWidget(self.paste_btn)
        header.addWidget(self.import_btn)
        header.addWidget(self.select_all_btn)
        header.addWidget(self.clear_btn)
        layout.addLayout(header)

        # Code Editor
        self.code_editor = CodeEditor()
        self.code_editor.setPlaceholderText("Paste or import your source code here...")
        layout.addWidget(self.code_editor, stretch=1)

        # Stats & File Info bar
        info_row = QHBoxLayout()
        self.file_info_label = QLabel("File: None")
        self.stats_label = QLabel("0 lines · 0 characters")
        info_row.addWidget(self.file_info_label)
        info_row.addStretch()
        info_row.addWidget(self.stats_label)
        layout.addLayout(info_row)

        # Bottom Automation Controls Card
        controls_card = QFrame()
        controls_card.setObjectName("Card")
        ctrl_layout = QHBoxLayout(controls_card)
        ctrl_layout.setContentsMargins(14, 12, 14, 12)
        ctrl_layout.setSpacing(12)

        ctrl_layout.addWidget(QLabel("Input Mode:"))
        self.quick_mode_combo = QComboBox()
        self.quick_mode_combo.addItem("Direct Insertion (Clipboard)", "clipboard")
        self.quick_mode_combo.addItem("Keyboard Typing", "keyboard")
        ctrl_layout.addWidget(self.quick_mode_combo)

        ctrl_layout.addWidget(QLabel("Target:"))
        self.target_combo = QComboBox()
        self.target_combo.addItem("Active Window (VS Code / Editor)")
        self.target_combo.addItem("Standard Text Editor")
        ctrl_layout.addWidget(self.target_combo)

        ctrl_layout.addStretch()

        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("PrimaryButton")
        self.pause_btn = QPushButton("Pause")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("DangerButton")

        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)

        ctrl_layout.addWidget(self.start_btn)
        ctrl_layout.addWidget(self.pause_btn)
        ctrl_layout.addWidget(self.stop_btn)
        layout.addWidget(controls_card)

        return page

    def switch_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        buttons = (self.nav_editor_btn, self.nav_settings_btn, self.nav_sessions_btn)
        for i, btn in enumerate(buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def apply_theme(self, theme: str) -> None:
        """Apply dark or light QSS stylesheet."""
        self.setStyleSheet(LIGHT_QSS if theme == "light" else DARK_QSS)

    def closeEvent(self, event) -> None:
        self.close_requested.emit()
        super().closeEvent(event)
