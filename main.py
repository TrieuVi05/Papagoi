from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from papagoi.ui.control_panel import ControlPanel


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Papagoi")
    app.setOrganizationName("Papagoi")

    try:
        window = ControlPanel()
    except Exception as exc:
        QMessageBox.critical(None, "Papagoi không thể khởi động", str(exc))
        return 1

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
