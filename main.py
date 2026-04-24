"""
ChicagoKeyboard - Typing sound feedback application.

Features:
  - Plays a sound on every keypress (global hook).
  - Dashboard to customize per-key sounds and volumes.
  - Import external audio files (.wav, .mp3, .ogg, .flac).
  - Runs in system tray.

Usage:
    python main.py
"""

import sys
import os

# Ensure project root is on path when running directly
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QObject, Signal

from core.config import ConfigManager
from core.audio_engine import AudioEngine
from core.key_listener import KeyListener
from core.sound_generator import ensure_default_sounds
from ui.main_window import MainWindow
from ui.tray_icon import TrayIcon


class AppController(QObject):
    """Orchestrates config, audio, listener, and UI."""

    def __init__(self):
        super().__init__()

        # Paths
        self.config_path = os.path.join(PROJECT_ROOT, "config.json")
        self.sounds_dir = os.path.join(PROJECT_ROOT, "resources", "sounds")

        # Generate default sounds if missing
        ensure_default_sounds(self.sounds_dir)

        # Core modules
        self.config = ConfigManager(self.config_path, self.sounds_dir)
        self.audio = AudioEngine(self.config)
        self.listener = KeyListener()

        # Wire signals
        self.listener.key_pressed.connect(self._on_key_pressed)

        # UI
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)

        self.window = MainWindow(self.config)
        self.tray = TrayIcon()

        self.tray.show_dashboard.connect(self._show_dashboard)
        self.tray.toggle_sounds.connect(self._set_enabled)
        self.tray.quit_app.connect(self._quit)
        self.window.dashboard.settings_changed.connect(self._on_settings_changed)

        # Initial state
        self.tray.set_sounds_enabled(self.config.is_enabled())
        self.tray.show()
        self.tray.show_welcome()

        # Preload sounds
        self.audio.preload_defaults()

        # Start listening
        self.listener.start()

    def _on_key_pressed(self, key):
        self.audio.play_for_key(key)

    def _show_dashboard(self):
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()

    def _set_enabled(self, enabled):
        self.config.set_enabled(enabled)
        self.window.dashboard.toggle_btn.setChecked(enabled)
        self.window.dashboard.toggle_btn.setText("Disable Sounds" if enabled else "Enable Sounds")

    def _on_settings_changed(self):
        self.tray.set_sounds_enabled(self.config.is_enabled())
        self.audio.refresh_cache()
        self.audio.preload_defaults()

    def _quit(self):
        self.listener.stop()
        self.app.quit()

    def run(self):
        return self.app.exec()


def main():
    controller = AppController()
    sys.exit(controller.run())


if __name__ == "__main__":
    main()
