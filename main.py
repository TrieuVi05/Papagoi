from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMessageBox

from papagoi.ui.control_panel import ControlPanel
from papagoi.ui.theme import APP_STYLESHEET


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Papagoi")
    app.setOrganizationName("Papagoi")
    app.setStyleSheet(APP_STYLESHEET)

    try:
        window = ControlPanel()
    except Exception as exc:
        QMessageBox.critical(None, "Papagoi không thể khởi động", str(exc))
        return 1

    window.show()
    window.raise_()
    window.activateWindow()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
