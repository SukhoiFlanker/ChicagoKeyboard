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
import shutil
import tempfile
import ctypes
import signal

from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QObject, QTimer

from core.config import ConfigManager
from core.audio_engine import AudioEngine
from core.key_listener import KeyListener
from core.sound_generator import ensure_default_sounds
from ui.main_window import MainWindow
from ui.tray_icon import TrayIcon


# ── Single-instance lock ──

LOCK_FILE_PATH = os.path.join(tempfile.gettempdir(), "ChicagoKeyboard_SingleInstance.lock")

# Windows AppUserModelID – required for the taskbar to show the correct icon.
APP_USER_MODEL_ID = "Neo.ChicagoKeyboard.1"


def _set_app_user_model_id():
    """Tell Windows which AppUserModelID this process belongs to.

    Without this, the taskbar may show a generic icon instead of the
    application icon embedded in the .exe.
    """
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def _acquire_single_instance_lock():
    """Return a file handle, or None if another instance is already running."""
    kernel32 = ctypes.windll.kernel32
    INVALID_HANDLE_VALUE = -1
    handle = kernel32.CreateFileW(
        LOCK_FILE_PATH,
        0x80000000 | 0x40000000,  # GENERIC_READ | GENERIC_WRITE
        0,  # No sharing (exclusive access)
        None,
        2,  # CREATE_ALWAYS
        0x80,  # FILE_ATTRIBUTE_NORMAL
        None
    )
    if handle == INVALID_HANDLE_VALUE:
        return None
    return handle


def _release_single_instance_lock(handle):
    if handle:
        ctypes.windll.kernel32.CloseHandle(handle)
        try:
            os.remove(LOCK_FILE_PATH)
        except OSError:
            pass


# ── Paths ──

def get_app_data_dir():
    """Return a writable user-data directory (outside the bundle)."""
    if sys.platform == 'win32':
        base = os.environ.get('APPDATA', os.path.expanduser('~'))
    else:
        base = os.path.expanduser('~/.local/share')
    path = os.path.join(base, 'ChicagoKeyboard')
    os.makedirs(path, exist_ok=True)
    return path


def get_bundle_dir():
    """Return the directory where the script/bundle resides."""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    else:
        return os.path.dirname(os.path.abspath(__file__))


PROJECT_ROOT = get_bundle_dir()
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def copy_defaults_to_user_dir(bundle_sounds_dir, user_sounds_dir):
    """Copy built-in sounds from the bundle to the writable user folder."""
    if not os.path.isdir(bundle_sounds_dir):
        return
    os.makedirs(user_sounds_dir, exist_ok=True)
    for name in os.listdir(bundle_sounds_dir):
        src = os.path.join(bundle_sounds_dir, name)
        dst = os.path.join(user_sounds_dir, name)
        if os.path.isfile(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)


# ── App Controller ──

class AppController(QObject):
    """Orchestrates config, audio, listener, and UI with robust lifecycle."""

    def __init__(self, single_instance_lock=None):
        # Qt must exist before creating any QObject or multimedia resources.
        app = QApplication.instance() or QApplication(sys.argv)
        super().__init__()
        self.app = app
        self._shutting_down = False
        self._single_instance_handle = single_instance_lock

        # Paths
        self.app_data_dir = get_app_data_dir()
        self.config_path = os.path.join(self.app_data_dir, "config.json")
        self.sounds_dir = os.path.join(self.app_data_dir, "sounds")
        self.bundle_sounds_dir = os.path.join(PROJECT_ROOT, "resources", "sounds")

        # Ensure defaults are available in the user folder
        ensure_default_sounds(self.bundle_sounds_dir)
        copy_defaults_to_user_dir(self.bundle_sounds_dir, self.sounds_dir)

        # Core modules
        self.config = ConfigManager(self.config_path, self.sounds_dir)
        self.audio = AudioEngine(self.config)
        self.listener = KeyListener()
        self.listener.key_pressed.connect(self._on_key_pressed)

        # Qt Application
        self.app.setQuitOnLastWindowClosed(False)

        # Set application-wide icon so the taskbar shows it correctly
        icon_path = os.path.join(PROJECT_ROOT, "resources", "app_icon.ico")
        if os.path.exists(icon_path):
            from PySide6.QtGui import QIcon
            self.app.setWindowIcon(QIcon(icon_path))
        self.app.setStyleSheet("""
            QMenu {
                background-color: #ffffff;
                color: #1d1d1f;
                border: 1px solid #e8e8ed;
                border-radius: 8px;
                padding: 6px;
            }
            QMenu::item {
                padding: 6px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #0071e3;
                color: #ffffff;
            }
            QMenu::separator {
                height: 1px;
                background-color: #e8e8ed;
                margin: 4px 8px;
            }
        """)

        # UI
        self.window = MainWindow(self.config)
        self.tray = TrayIcon()

        self.tray.show_dashboard.connect(self._show_dashboard)
        self.tray.toggle_sounds.connect(self._set_enabled)
        self.tray.quit_app.connect(self._shutdown)
        self.window.close_requested.connect(self._shutdown)
        self.window.hidden_to_tray.connect(self.tray.show_welcome)
        self.window.dashboard.settings_changed.connect(self._on_settings_changed)
        self.window.dashboard.sounds_changed.connect(self._on_sounds_changed)
        self.audio.load_failed.connect(self._on_audio_error)

        # Ensure cleanup on exit
        self.app.aboutToQuit.connect(self._on_about_to_quit)

        # Handle OS signals (Ctrl+C, etc.)
        self._setup_signal_handlers()

        # Initial tray state
        self.tray.set_sounds_enabled(self.config.is_enabled())
        self.tray.show()

        # Show main window on startup
        self.window.show()

        # Start global keyboard listener
        try:
            self.listener.start()
        except Exception as e:
            QMessageBox.critical(
                None,
                "Startup Error",
                f"Failed to start keyboard listener:\n\n{e}\n\n"
                "The app will run but key sounds will not work.",
            )

        # Preload sounds to reduce first-play latency
        self.audio.preload_defaults()

    def _setup_signal_handlers(self):
        """Wire SIGINT so Ctrl+C works inside the Qt event loop."""
        def _handler(signum, frame):
            self._shutdown()

        signal.signal(signal.SIGINT, _handler)
        if hasattr(signal, 'SIGTERM'):
            signal.signal(signal.SIGTERM, _handler)

        # Wake the event loop periodically so Python can process signals
        self._signal_timer = QTimer(self)
        self._signal_timer.timeout.connect(lambda: None)
        self._signal_timer.start(250)

    def _on_key_pressed(self, key):
        self.audio.play_for_key(key)
        # Visual feedback on the dashboard keyboard
        if self.window.isVisible():
            self.window.highlight_key(key)

    def _show_dashboard(self):
        self.window.show()
        self.window.raise_()
        self.window.activateWindow()

    def _set_enabled(self, enabled):
        self.config.set_enabled(enabled)
        db = self.window.dashboard
        db.toggle_btn.setChecked(enabled)
        db.toggle_btn.setText("On" if enabled else "Off")
        db._update_toggle_style()

    def _on_settings_changed(self):
        self.tray.set_sounds_enabled(self.config.is_enabled())
        self.audio.preload_defaults()

    def _on_sounds_changed(self):
        self.audio.refresh_cache()
        self.audio.preload_defaults()

    def _on_audio_error(self, filename):
        self.tray.showMessage(
            "Audio unavailable",
            f"Could not play '{filename}'. Please reimport it using Import Audio.",
        )

    def _shutdown(self):
        """Graceful shutdown: stop listener, clean resources, exit."""
        if self._shutting_down:
            return
        self._shutting_down = True

        # Stop keyboard listener and wait for thread to die
        try:
            self.listener.stop()
            self.listener.join(timeout=2.0)
        except Exception:
            pass

        # Clean audio cache
        try:
            self.audio.shutdown()
        except Exception:
            pass

        # Hide tray so it doesn't linger after process exit
        try:
            self.tray.hide()
        except Exception:
            pass

        # Release instance lock
        _release_single_instance_lock(self._single_instance_handle)
        self._single_instance_handle = None

        # Quit Qt event loop
        self.app.quit()

    def _on_about_to_quit(self):
        """Called right before QApplication exits."""
        self._shutdown()

    def run(self):
        try:
            return self.app.exec()
        finally:
            self._shutdown()


def main():
    # Set Windows AppUserModelID as early as possible (before any window or
    # QApplication is created) so the taskbar picks up the correct icon.
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass

    # Single-instance check (before Qt is initialized)
    lock = _acquire_single_instance_lock()
    if not lock:
        sys.exit(0)

    controller = AppController(lock)
    try:
        sys.exit(controller.run())
    finally:
        _release_single_instance_lock(lock)


if __name__ == "__main__":
    main()
