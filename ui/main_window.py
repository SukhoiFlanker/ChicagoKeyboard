"""
Main application window that hosts the Dashboard.
"""

from PySide6.QtWidgets import QMainWindow, QApplication
from PySide6.QtCore import Qt

from ui.dashboard import Dashboard


class MainWindow(QMainWindow):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ChicagoKeyboard")
        self.setMinimumSize(840, 640)

        self.dashboard = Dashboard(config_manager)
        self.setCentralWidget(self.dashboard)

    def closeEvent(self, event):
        # Minimize to tray instead of quitting
        event.ignore()
        self.hide()
