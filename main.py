"""KeyFlow application entry point."""

from pathlib import Path
import sys

from PySide6.QtWidgets import QApplication

from app.application_controller import ApplicationController
from app.main_window import MainWindow
from utils.logger import setup_logger


def main() -> int:
    """Initialize logging, Qt application, main window, and controller."""
    log_dir = Path(__file__).resolve().parent / "logs"
    setup_logger(log_dir=log_dir)

    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName("KeyFlow")
    qt_app.setApplicationVersion("1.0.0")

    window = MainWindow()
    controller = ApplicationController(window)
    qt_app.aboutToQuit.connect(controller.shutdown)

    window.show()
    return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
