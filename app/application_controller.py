"""Application controller connecting PySide6 UI to KeyFlow core & automation."""

from PySide6.QtCore import QThread, QTimer
from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QMessageBox

from app.dialogs.about_dialog import AboutDialog
from app.dialogs.import_dialog import open_import_file_dialog
from app.main_window import MainWindow
from automation.typing_worker import TypingWorker
from config.settings import SettingsManager
from core.automation_config import AutomationConfig
from core.code_manager import CodeManager
from core.session_manager import SessionManager
from core.session_state import SessionState
from utils.file_utils import FileImportError
from utils.logger import get_logger

logger = get_logger("controller")


class ApplicationController:
    """Mediates between MainWindow, CodeManager, SettingsManager, SessionManager, and TypingWorker."""

    def __init__(
        self,
        window: MainWindow,
        code_manager: CodeManager | None = None,
        settings_manager: SettingsManager | None = None,
        session_manager: SessionManager | None = None,
    ) -> None:
        self.window = window
        self.code_manager = code_manager or CodeManager()
        self.settings_manager = settings_manager or SettingsManager()
        self.session_manager = session_manager or SessionManager()

        self._worker_thread: QThread | None = None
        self._worker: TypingWorker | None = None
        self._stop_shortcut: QShortcut | None = None
        self._global_esc_listener = None

        self._elapsed_timer = QTimer(self.window)
        self._elapsed_timer.setInterval(200)
        self._elapsed_timer.timeout.connect(self._refresh_session_ui)

        self._connect_signals()
        self._load_initial_settings()
        self._refresh_ui_state()

    def _connect_signals(self) -> None:
        w = self.window

        # Editor actions
        w.paste_btn.clicked.connect(self.handle_paste)
        w.import_btn.clicked.connect(self.handle_import_file)
        w.select_all_btn.clicked.connect(w.code_editor.selectAll)
        w.clear_btn.clicked.connect(self.handle_clear)
        w.code_editor.textChanged.connect(self.handle_editor_text_changed)
        w.language_combo.currentIndexChanged.connect(self.handle_language_changed)

        # Quick mode sync
        w.quick_mode_combo.currentIndexChanged.connect(self.handle_quick_mode_changed)

        # Automation controls (Editor page & Session page)
        w.start_btn.clicked.connect(self.handle_start)
        w.pause_btn.clicked.connect(self.handle_pause_or_resume)
        w.stop_btn.clicked.connect(self.handle_stop)

        w.session_panel.pause_clicked.connect(self.handle_pause_or_resume)
        w.session_panel.resume_clicked.connect(self.handle_pause_or_resume)
        w.session_panel.stop_clicked.connect(self.handle_stop)

        # Settings
        w.settings_panel.settings_changed.connect(self.handle_settings_saved)
        w.settings_panel.reset_requested.connect(self.handle_settings_reset)

        # About & Shutdown
        w.nav_about_btn.clicked.connect(self.handle_about)
        w.close_requested.connect(self.shutdown)

        # System tray controls
        w.tray_pause_action.triggered.connect(self.handle_pause_or_resume)
        w.tray_stop_action.triggered.connect(self.handle_stop)
        w.tray_quit_action.triggered.connect(QApplication.quit)

    def _load_initial_settings(self) -> None:
        settings = self.settings_manager.all()
        self.window.settings_panel.load_settings(settings)
        self.window.apply_theme(settings.get("theme", "dark"))

        mode = settings.get("input_mode", "clipboard")
        idx = self.window.quick_mode_combo.findData(mode)
        if idx >= 0:
            self.window.quick_mode_combo.setCurrentIndex(idx)

        default_lang = settings.get("default_language", "python")
        lang_idx = self.window.language_combo.findData(default_lang)
        if lang_idx >= 0:
            self.window.language_combo.setCurrentIndex(lang_idx)
        self.window.code_editor.set_language(default_lang)

        self._bind_stop_shortcut(settings.get("stop_shortcut", "esc"))

    def _bind_stop_shortcut(self, shortcut_str: str) -> None:
        if self._stop_shortcut is not None:
            self._stop_shortcut.setEnabled(False)
            self._stop_shortcut.deleteLater()
        seq_map = {"esc": "Esc", "ctrl+shift+s": "Ctrl+Shift+S", "f12": "F12"}
        self._stop_shortcut = QShortcut(QKeySequence(seq_map.get(shortcut_str, "Esc")), self.window)
        self._stop_shortcut.activated.connect(self.handle_stop)

    def handle_paste(self) -> None:
        clipboard_text = QGuiApplication.clipboard().text()
        if not clipboard_text:
            QMessageBox.information(self.window, "Clipboard Empty", "No text found on the clipboard.")
            return
        lang = self.window.language_combo.currentData() or "python"
        self.code_manager.load_from_paste(clipboard_text, language=lang)
        self.window.code_editor.blockSignals(True)
        self.window.code_editor.setPlainText(clipboard_text)
        self.window.code_editor.blockSignals(False)
        self._prepare_session_if_valid()
        self._refresh_ui_state()

    def handle_import_file(self) -> None:
        path = open_import_file_dialog(self.window)
        if path is None:
            return
        max_mb = int(self.settings_manager.get("max_file_size_mb", 2))
        try:
            doc = self.code_manager.load_from_file(path, max_size_mb=max_mb)
        except FileImportError as exc:
            logger.warning("Import failed: %s", exc)
            QMessageBox.warning(self.window, "Import Failed", str(exc))
            return

        self.window.code_editor.blockSignals(True)
        self.window.code_editor.setPlainText(doc.content)
        self.window.code_editor.blockSignals(False)

        lang_idx = self.window.language_combo.findData(doc.language)
        if lang_idx >= 0:
            self.window.language_combo.setCurrentIndex(lang_idx)
        self.window.code_editor.set_language(doc.language)

        self._prepare_session_if_valid()
        self._refresh_ui_state()

    def handle_clear(self) -> None:
        if self.session_manager.is_active():
            return
        self.code_manager.clear()
        self.window.code_editor.blockSignals(True)
        self.window.code_editor.clear()
        self.window.code_editor.blockSignals(False)
        self.session_manager.reset()
        self._refresh_ui_state()

    def handle_editor_text_changed(self) -> None:
        if self.session_manager.is_active():
            return
        text = self.window.code_editor.toPlainText()
        lang = self.window.language_combo.currentData() or "python"
        if not text.strip():
            self.code_manager.clear()
            self.session_manager.reset()
        else:
            self.code_manager.update_content(text, language=lang)
            self._prepare_session_if_valid()
        self._refresh_ui_state()

    def handle_language_changed(self) -> None:
        lang = self.window.language_combo.currentData() or "python"
        self.window.code_editor.set_language(lang)
        doc = self.code_manager.get_document()
        if doc is not None:
            self.code_manager.update_content(doc.content, language=lang)
        self._refresh_ui_state()

    def handle_quick_mode_changed(self) -> None:
        mode = self.window.quick_mode_combo.currentData()
        if mode:
            self.settings_manager.update({"input_mode": mode})
            self.window.settings_panel.load_settings(self.settings_manager.all())

    def handle_settings_saved(self, new_settings: dict) -> None:
        updated = self.settings_manager.update(new_settings)
        self.window.apply_theme(updated.get("theme", "dark"))
        mode_idx = self.window.quick_mode_combo.findData(updated.get("input_mode", "clipboard"))
        if mode_idx >= 0:
            self.window.quick_mode_combo.setCurrentIndex(mode_idx)
        self._bind_stop_shortcut(updated.get("stop_shortcut", "esc"))
        self._refresh_ui_state()
        QMessageBox.information(self.window, "Settings Saved", "Preferences have been saved.")

    def handle_settings_reset(self) -> None:
        defaults = self.settings_manager.reset_to_defaults()
        self.window.settings_panel.load_settings(defaults)
        self.window.apply_theme(defaults.get("theme", "dark"))
        self._bind_stop_shortcut(defaults.get("stop_shortcut", "esc"))
        self._refresh_ui_state()

    def _prepare_session_if_valid(self) -> None:
        doc = self.code_manager.get_document()
        if doc is None or not doc.content.strip():
            return
        config = AutomationConfig.from_settings(
            self.settings_manager.all(),
            target_name=self.window.target_combo.currentText(),
        )
        try:
            self.session_manager.load_session_inputs(doc, config)
        except ValueError as exc:
            logger.warning("Session validation failed: %s", exc)

    def handle_start(self) -> None:
        if self.session_manager.is_active():
            return

        doc = self.code_manager.get_document()
        if doc is None or not doc.content.strip():
            QMessageBox.warning(self.window, "No Code", "Please paste or import code first.")
            return

        config = AutomationConfig.from_settings(
            self.settings_manager.all(),
            target_name=self.window.target_combo.currentText(),
        )

        if config.require_confirmation:
            reply = QMessageBox.question(
                self.window,
                "Confirm Automation",
                f"Start {config.mode} entry of {doc.character_count} characters "
                f"({doc.line_count} lines) after a {config.initial_delay:.1f}s delay?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        try:
            self.session_manager.load_session_inputs(doc, config)
            self.session_manager.start()
        except Exception as exc:
            QMessageBox.critical(self.window, "Cannot Start Session", str(exc))
            return

        self._launch_worker(doc.content, config)
        self._start_global_esc_listener()
        self._elapsed_timer.start()
        if self.settings_manager.get("hide_to_tray_on_start", True):
            self.window.hide_to_tray()
        self._refresh_ui_state()

    def _launch_worker(self, content: str, config: AutomationConfig) -> None:
        self._worker_thread = QThread(self.window)
        self._worker = TypingWorker(content=content, config=config)
        self._worker.moveToThread(self._worker_thread)

        self._worker_thread.started.connect(self._worker.run)
        self._worker.countdown.connect(self.window.session_panel.set_countdown)
        self._worker.progress.connect(self._on_worker_progress)
        self._worker.completed.connect(self._on_worker_completed)
        self._worker.cancelled.connect(self._on_worker_cancelled)
        self._worker.failed.connect(self._on_worker_failed)

        self._worker.completed.connect(self._cleanup_worker)
        self._worker.cancelled.connect(self._cleanup_worker)
        self._worker.failed.connect(self._cleanup_worker)

        self._worker_thread.start()

    def _start_global_esc_listener(self) -> None:
        """Listen for Esc globally during active automation for emergency stop."""
        self._stop_global_esc_listener()
        if self.settings_manager.get("stop_shortcut", "esc") != "esc":
            return
        try:
            from pynput import keyboard

            def on_press(key):
                if key == keyboard.Key.esc:
                    QTimer.singleShot(0, self.handle_stop)

            self._global_esc_listener = keyboard.Listener(on_press=on_press)
            self._global_esc_listener.start()
        except Exception:
            logger.debug("Global Esc listener unavailable in this environment.")

    def _stop_global_esc_listener(self) -> None:
        if self._global_esc_listener is not None:
            try:
                self._global_esc_listener.stop()
            except Exception:
                pass
            self._global_esc_listener = None

    def handle_pause_or_resume(self) -> None:
        if self._worker is None:
            return
        state = self.session_manager.state
        if state == SessionState.RUNNING:
            self._worker.pause()
            self.session_manager.pause()
        elif state == SessionState.PAUSED:
            self._worker.resume()
            self.session_manager.resume()
        self._refresh_ui_state()

    def handle_stop(self) -> None:
        if not self.session_manager.is_active():
            return
        if self._worker is not None:
            self._worker.cancel()

    def _on_worker_progress(self, processed: int, _total: int) -> None:
        self.session_manager.update_progress(processed)
        self._refresh_session_ui()

    def _on_worker_completed(self) -> None:
        if self.session_manager.state == SessionState.RUNNING:
            self.session_manager.complete()
        self._elapsed_timer.stop()
        self._stop_global_esc_listener()
        self.window.session_panel.set_countdown(0.0)
        self._refresh_ui_state()

    def _on_worker_cancelled(self) -> None:
        if self.session_manager.is_active():
            self.session_manager.stop()
        self._elapsed_timer.stop()
        self._stop_global_esc_listener()
        self.window.session_panel.set_countdown(0.0)
        self._refresh_ui_state()

    def _on_worker_failed(self, error_msg: str) -> None:
        if self.session_manager.is_active() or self.session_manager.state == SessionState.READY:
            self.session_manager.fail(error_msg)
        self._elapsed_timer.stop()
        self._stop_global_esc_listener()
        self.window.session_panel.set_countdown(0.0)
        self._refresh_ui_state()
        QMessageBox.critical(self.window, "Automation Error", error_msg)

    def _cleanup_worker(self) -> None:
        if self._worker_thread is not None:
            self._worker_thread.quit()
            self._worker_thread.wait(3000)
            self._worker_thread.deleteLater()
            self._worker_thread = None
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None

    def _refresh_session_ui(self) -> None:
        session = self.session_manager.current_session
        state = self.session_manager.state.value
        if session is None:
            self.window.session_panel.update_state(state=state)
        else:
            self.window.session_panel.update_state(
                state=state,
                session_id=session.session_id,
                processed=session.processed_characters,
                total=session.total_characters,
                elapsed=session.elapsed_seconds,
                error_message=session.error_message,
            )

    def _refresh_ui_state(self) -> None:
        stats = self.code_manager.get_stats()
        state = self.session_manager.state
        active = self.session_manager.is_active()
        show_ind = bool(self.settings_manager.get("show_activity_indicator", True))

        self.window.file_info_label.setText(f"File: {stats['file_name']}")
        self.window.stats_label.setText(f"{stats['lines']} lines · {stats['characters']} characters")
        self.window.status_bar.set_document_stats(
            str(stats["file_name"]),
            str(stats["language"]),
            int(stats["characters"]),
            int(stats["lines"]),
        )
        self.window.status_bar.set_state(state.value, active=active, show_indicator=show_ind)

        has_code = int(stats["characters"]) > 0
        self.window.start_btn.setEnabled(has_code and not active)
        self.window.pause_btn.setEnabled(active)
        self.window.pause_btn.setText("Resume" if state == SessionState.PAUSED else "Pause")
        self.window.stop_btn.setEnabled(active)
        self.window.code_editor.setReadOnly(active)

        self.window.tray_pause_action.setEnabled(active)
        self.window.tray_pause_action.setText("Resume" if state == SessionState.PAUSED else "Pause")
        self.window.tray_stop_action.setEnabled(active)
        self.window.tray_icon.setToolTip(f"KeyFlow — {state.value}")

        self._refresh_session_ui()

    def handle_about(self) -> None:
        AboutDialog(self.window).exec()

    def shutdown(self) -> None:
        """Cleanly cancel any active worker and stop background threads on exit."""
        self._elapsed_timer.stop()
        self._stop_global_esc_listener()
        self.window.tray_icon.hide()
        if self._worker is not None:
            self._worker.cancel()
        if self._worker_thread is not None and self._worker_thread.isRunning():
            self._worker_thread.quit()
            self._worker_thread.wait(3000)
