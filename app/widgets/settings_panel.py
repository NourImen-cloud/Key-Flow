"""Settings configuration panel widget."""

from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class SettingsPanel(QWidget):
    """Interactive settings form bound to SettingsManager."""

    settings_changed = Signal(dict)
    reset_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._loading = False
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        title = QLabel("Automation & Application Settings")
        title.setObjectName("SectionTitle")
        root.addWidget(title)

        # Automation Behavior Group
        auto_group = QGroupBox("Automation Behavior")
        auto_form = QFormLayout(auto_group)
        auto_form.setSpacing(12)

        self.input_mode_combo = QComboBox()
        self.input_mode_combo.addItem("Direct Insertion (Clipboard)", "clipboard")
        self.input_mode_combo.addItem("Keyboard Typing (pynput)", "keyboard")
        auto_form.addRow("Input Mode:", self.input_mode_combo)

        self.cps_spin = QDoubleSpinBox()
        self.cps_spin.setRange(1.0, 500.0)
        self.cps_spin.setSingleStep(5.0)
        self.cps_spin.setSuffix(" chars/sec")
        auto_form.addRow("Typing Speed:", self.cps_spin)

        self.initial_delay_spin = QDoubleSpinBox()
        self.initial_delay_spin.setRange(0.0, 30.0)
        self.initial_delay_spin.setSingleStep(0.5)
        self.initial_delay_spin.setSuffix(" s")
        auto_form.addRow("Initial Preparation Delay:", self.initial_delay_spin)

        self.line_delay_spin = QDoubleSpinBox()
        self.line_delay_spin.setRange(0.0, 10.0)
        self.line_delay_spin.setSingleStep(0.05)
        self.line_delay_spin.setSuffix(" s")
        auto_form.addRow("Line Delay:", self.line_delay_spin)

        self.random_pause_check = QCheckBox("Pause briefly at random points while typing")
        auto_form.addRow("Random Pauses:", self.random_pause_check)

        pause_range_row = QHBoxLayout()
        self.random_pause_min_spin = QDoubleSpinBox()
        self.random_pause_min_spin.setRange(0.05, 10.0)
        self.random_pause_min_spin.setSingleStep(0.1)
        self.random_pause_min_spin.setSuffix(" s min")

        self.random_pause_max_spin = QDoubleSpinBox()
        self.random_pause_max_spin.setRange(0.05, 15.0)
        self.random_pause_max_spin.setSingleStep(0.1)
        self.random_pause_max_spin.setSuffix(" s max")

        pause_range_row.addWidget(self.random_pause_min_spin)
        pause_range_row.addWidget(self.random_pause_max_spin)
        auto_form.addRow("Pause Duration:", pause_range_row)

        self.preserve_indent_check = QCheckBox("Preserve spaces and tabs")
        auto_form.addRow("Indentation:", self.preserve_indent_check)

        self.preserve_newlines_check = QCheckBox("Preserve line endings")
        auto_form.addRow("Newlines:", self.preserve_newlines_check)

        self.auto_indent_comp_check = QCheckBox(
            "Clear target editor auto-indent after Enter (for VS Code / IDEs)"
        )
        auto_form.addRow("Auto-Indent Compensation:", self.auto_indent_comp_check)

        root.addWidget(auto_group)

        # Safety & UI Group
        ui_group = QGroupBox("Safety & Interface")
        ui_form = QFormLayout(ui_group)
        ui_form.setSpacing(12)

        self.confirm_check = QCheckBox("Require explicit confirmation before starting")
        ui_form.addRow("Start Confirmation:", self.confirm_check)

        self.indicator_check = QCheckBox("Show active automation indicator")
        ui_form.addRow("Activity Indicator:", self.indicator_check)

        self.hide_to_tray_check = QCheckBox("Hide window to system tray while automation runs")
        ui_form.addRow("Tray Behavior:", self.hide_to_tray_check)

        self.stop_shortcut_combo = QComboBox()
        self.stop_shortcut_combo.addItem("Esc", "esc")
        self.stop_shortcut_combo.addItem("Ctrl+Shift+S", "ctrl+shift+s")
        self.stop_shortcut_combo.addItem("F12", "f12")
        ui_form.addRow("Emergency Stop Shortcut:", self.stop_shortcut_combo)

        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Dark", "dark")
        self.theme_combo.addItem("Light", "light")
        ui_form.addRow("Interface Theme:", self.theme_combo)

        root.addWidget(ui_group)

        # Actions
        btn_row = QHBoxLayout()
        self.reset_btn = QPushButton("Reset to Defaults")
        self.apply_btn = QPushButton("Save Settings")
        self.apply_btn.setObjectName("PrimaryButton")
        btn_row.addWidget(self.reset_btn)
        btn_row.addStretch()
        btn_row.addWidget(self.apply_btn)
        root.addLayout(btn_row)
        root.addStretch()

        self.apply_btn.clicked.connect(self._emit_settings)
        self.reset_btn.clicked.connect(self.reset_requested.emit)

    def load_settings(self, settings: dict[str, Any]) -> None:
        """Populate form controls from a settings dictionary."""
        self._loading = True
        try:
            self._set_combo_data(self.input_mode_combo, settings.get("input_mode", "clipboard"))
            self.cps_spin.setValue(float(settings.get("chars_per_second", 40.0)))
            self.initial_delay_spin.setValue(float(settings.get("initial_delay", 3.0)))
            self.line_delay_spin.setValue(float(settings.get("line_delay", 0.0)))
            self.random_pause_check.setChecked(bool(settings.get("random_pause_enabled", True)))
            self.random_pause_min_spin.setValue(float(settings.get("random_pause_min", 0.4)))
            self.random_pause_max_spin.setValue(float(settings.get("random_pause_max", 1.4)))
            self.preserve_indent_check.setChecked(bool(settings.get("preserve_indentation", True)))
            self.preserve_newlines_check.setChecked(bool(settings.get("preserve_newlines", True)))
            self.auto_indent_comp_check.setChecked(bool(settings.get("auto_indent_compensation", False)))
            self.confirm_check.setChecked(bool(settings.get("require_confirmation", True)))
            self.indicator_check.setChecked(bool(settings.get("show_activity_indicator", True)))
            self.hide_to_tray_check.setChecked(bool(settings.get("hide_to_tray_on_start", True)))
            self._set_combo_data(self.stop_shortcut_combo, settings.get("stop_shortcut", "esc"))
            self._set_combo_data(self.theme_combo, settings.get("theme", "dark"))
        finally:
            self._loading = False

    def collect_settings(self) -> dict[str, Any]:
        """Return current form values as a settings dict."""
        return {
            "input_mode": self.input_mode_combo.currentData(),
            "chars_per_second": self.cps_spin.value(),
            "initial_delay": self.initial_delay_spin.value(),
            "line_delay": self.line_delay_spin.value(),
            "random_pause_enabled": self.random_pause_check.isChecked(),
            "random_pause_min": self.random_pause_min_spin.value(),
            "random_pause_max": self.random_pause_max_spin.value(),
            "preserve_indentation": self.preserve_indent_check.isChecked(),
            "preserve_newlines": self.preserve_newlines_check.isChecked(),
            "auto_indent_compensation": self.auto_indent_comp_check.isChecked(),
            "require_confirmation": self.confirm_check.isChecked(),
            "show_activity_indicator": self.indicator_check.isChecked(),
            "hide_to_tray_on_start": self.hide_to_tray_check.isChecked(),
            "stop_shortcut": self.stop_shortcut_combo.currentData(),
            "theme": self.theme_combo.currentData(),
        }

    def _emit_settings(self) -> None:
        if not self._loading:
            self.settings_changed.emit(self.collect_settings())

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: Any) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
