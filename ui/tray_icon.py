"""
System tray icon for ChicagoKeyboard.
"""

import os
import sys

from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QIcon, QAction
from PySide6.QtCore import QObject, Signal, Qt


def get_resource_dir():
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, 'resources')
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources')


class TrayIcon(QSystemTrayIcon):
    show_dashboard = Signal()
    toggle_sounds = Signal(bool)
    quit_app = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setToolTip("ChicagoKeyboard")

        icon_path = os.path.join(get_resource_dir(), 'app_icon.ico')
        if os.path.exists(icon_path):
            self.setIcon(QIcon(icon_path))
        else:
            # Fallback programmatic icon
            from PySide6.QtGui import QPixmap, QPainter, QColor, QFont
            pixmap = QPixmap(64, 64)
            pixmap.fill(QColor("#2c3e50"))
            painter = QPainter(pixmap)
            painter.setPen(QColor("#ecf0f1"))
            painter.setFont(QFont("Arial", 28, QFont.Bold))
            painter.drawText(pixmap.rect(), Qt.AlignCenter, "CK")
            painter.end()
            self.setIcon(QIcon(pixmap))

        self.menu = QMenu()

        self.dashboard_action = QAction("Open Dashboard")
        self.dashboard_action.triggered.connect(self.show_dashboard.emit)
        self.menu.addAction(self.dashboard_action)

        self.menu.addSeparator()

        self.toggle_action = QAction("Sounds Enabled")
        self.toggle_action.setCheckable(True)
        self.toggle_action.setChecked(True)
        self.toggle_action.triggered.connect(self.toggle_sounds.emit)
        self.menu.addAction(self.toggle_action)

        self.menu.addSeparator()

        self.quit_action = QAction("Quit")
        self.quit_action.triggered.connect(self.quit_app.emit)
        self.menu.addAction(self.quit_action)

        self.setContextMenu(self.menu)
        self.activated.connect(self._on_activated)

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.show_dashboard.emit()

    def set_sounds_enabled(self, enabled):
        self.toggle_action.setChecked(enabled)
        self.toggle_action.setText("Sounds Enabled" if enabled else "Sounds Disabled")

    def show_welcome(self):
        self.showMessage(
            "ChicagoKeyboard",
            "Running in the background. Double-click the tray icon to open the Dashboard.",
            QSystemTrayIcon.Information,
            3000
        )
