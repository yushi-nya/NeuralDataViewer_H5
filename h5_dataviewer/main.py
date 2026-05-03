"""Application entry point for H5 Neural Behavior DataViewer."""

from __future__ import annotations

import sys

if __package__:
    from .viewer.qt_compat import QApplication
    from .viewer.main_window import MainWindow
else:  # Allows running with: python h5_dataviewer/main.py
    from viewer.qt_compat import QApplication
    from viewer.main_window import MainWindow


def main() -> int:
    """Start the Qt application."""
    app = QApplication(sys.argv)
    app.setApplicationName("H5 Neural Behavior DataViewer")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
