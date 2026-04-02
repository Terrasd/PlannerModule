from __future__ import annotations

import sys

from PyQt6.QtWidgets import QApplication

from .core.constants import APP_NAME
from .ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
