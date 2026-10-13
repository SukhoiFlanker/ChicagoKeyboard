"""
Main application window that hosts the Dashboard.
"""

import os
import sys

from PySide6.QtWidgets import QMainWindow, QSystemTrayIcon
from PySide6.QtGui import QIcon
from PySide6.QtCore import Signal

from ui.dashboard import Dashboard


def get_resource_dir():
    if getattr(sys, 'frozen', False):
        return os.path.join(sys._MEIPASS, 'resources')
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources')


class MainWindow(QMainWindow):
    close_requested = Signal()
    hidden_to_tray = Signal()

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ChicagoKeyboard")
        self.setMinimumSize(820, 560)

        icon_path = os.path.join(get_resource_dir(), 'app_icon.ico')
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.dashboard = Dashboard(config_manager)
        self.setCentralWidget(self.dashboard)

    def highlight_key(self, key_name):
        """Forward key-press highlight to the dashboard."""
        self.dashboard.highlight_key(key_name)

    def showEvent(self, event):
        super().showEvent(event)
        self._set_native_window_icon()

    def _set_native_window_icon(self):
        """Directly set the window icon via Win32 API for taskbar compatibility.

        Qt's setWindowIcon sometimes fails to propagate to the Windows taskbar
        for PyInstaller-packaged apps. This bypasses Qt and talks directly to
        the window manager.
        """
        try:
            import ctypes
            from ctypes import wintypes

            icon_path = os.path.join(get_resource_dir(), 'app_icon.ico')
            if not os.path.exists(icon_path):
                return

            user32 = ctypes.windll.user32
            LR_LOADFROMFILE = 0x00000010
            IMAGE_ICON = 1
            WM_SETICON = 0x80
            ICON_SMALL = 0
            ICON_BIG = 1

            # Explicit argtypes are required on 64-bit Windows so that pointer
            # values (HWND, HICON) are not truncated to 32-bit c_int defaults.
            user32.LoadImageW.argtypes = [
                wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                wintypes.INT, wintypes.INT, wintypes.UINT,
            ]
            user32.LoadImageW.restype = wintypes.HANDLE

            hicon = user32.LoadImageW(
                None,
                icon_path,
                IMAGE_ICON,
                0, 0,
                LR_LOADFROMFILE
            )

            if hicon:
                hwnd = int(self.winId())

                user32.SendMessageW.argtypes = [
                    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                ]
                user32.SendMessageW.restype = wintypes.LPARAM

                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon)
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon)
        except Exception:
            pass

    def closeEvent(self, event):
        if QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self.hide()
            self.hidden_to_tray.emit()
        else:
            # Do not leave an inaccessible background process without a tray.
            event.accept()
            self.close_requested.emit()
