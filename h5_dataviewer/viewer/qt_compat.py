"""Qt binding compatibility layer.

The app prefers PyQt6. If PyQt6 is unavailable, it falls back to PySide6.
Keep all Qt imports centralized here so the rest of the code stays unchanged.
"""

from __future__ import annotations

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import (
        QApplication,
        QComboBox,
        QFileDialog,
        QHBoxLayout,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QMainWindow,
        QMessageBox,
        QPushButton,
        QSplitter,
        QVBoxLayout,
        QWidget,
    )

    QT_API = "PyQt6"
except ImportError:
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import (
            QApplication,
            QComboBox,
            QFileDialog,
            QHBoxLayout,
            QLabel,
            QListWidget,
            QListWidgetItem,
            QMainWindow,
            QMessageBox,
            QPushButton,
            QSplitter,
            QVBoxLayout,
            QWidget,
        )

        QT_API = "PySide6"
    except ImportError as exc:
        raise ImportError(
            "Neither PyQt6 nor PySide6 is installed. Install one of them, for example: "
            "pip install PyQt6"
        ) from exc

