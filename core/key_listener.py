"""
Global keyboard listener using pynput.
Runs in a background thread and emits signals for each key press.
"""

from PySide6.QtCore import QObject, Signal
from pynput import keyboard


# Map character keys and pynput key names to friendly names used in the dashboard
CHAR_TO_KEY_NAME = {
    ' ': 'space',
    ',': 'comma',
    '.': 'period',
    '/': 'slash',
    ';': 'semicolon',
    "'": 'quote',
    '-': 'minus',
    '=': 'equal',
    '[': 'bracketleft',
    ']': 'bracketright',
    '`': 'grave',
    '\\': 'backslash',
    # pynput distinguishes left/right modifiers; we treat them as the same key
    'shift_l': 'shift',
    'shift_r': 'shift',
    'ctrl_l': 'ctrl',
    'ctrl_r': 'ctrl',
    'alt_l': 'alt',
    'alt_r': 'alt',
}


class KeyListener(QObject):
    key_pressed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._listener = None
        self._running = False

    def _on_press(self, key):
        try:
            if hasattr(key, 'char') and key.char is not None:
                key_name = key.char.lower()
            else:
                key_name = key.name
        except AttributeError:
            key_name = str(key)

        # Normalize character keys to our friendly naming scheme
        key_name = CHAR_TO_KEY_NAME.get(key_name, key_name)

        self.key_pressed.emit(key_name)

    def start(self):
        if self._running:
            return
        self._running = True
        self._listener = keyboard.Listener(on_press=self._on_press)
        self._listener.start()

    def stop(self):
        self._running = False
        if self._listener:
            self._listener.stop()

    def join(self, timeout=None):
        """Wait for the listener thread to finish."""
        if self._listener is not None:
            self._listener.join(timeout=timeout)
            if not self._listener.is_alive():
                self._listener = None

    def is_running(self):
        return self._running and self._listener is not None and self._listener.is_alive()
