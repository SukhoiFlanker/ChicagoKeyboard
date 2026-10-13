"""
Audio engine using PySide6.QtMultimedia.QSoundEffect.
Loads sounds into memory for low-latency playback.
"""

from time import monotonic

from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtCore import QUrl, QObject, Signal


class AudioEngine(QObject):
    load_failed = Signal(str)
    RETRY_DELAY_SECONDS = 2.0

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self._cache = {}   # filename -> QSoundEffect
        self._pending = {}  # filename -> most recent key; never queue a burst
        self._retry_after = {}
        self._reported_errors = set()

    def _load(self, filename):
        """Load a sound file into cache."""
        if filename in self._cache:
            return self._cache[filename]

        path = self.config.resolve_sound_path(filename)
        effect = QSoundEffect(self)
        self._cache[filename] = effect
        effect.statusChanged.connect(lambda: self._on_status_changed(filename, effect))
        effect.setSource(QUrl.fromLocalFile(path))
        # QSoundEffect loads asynchronously by default, but for local small WAVs
        # it is usually fast enough. We do not block here.
        return effect

    def _on_status_changed(self, filename, effect):
        if self._cache.get(filename) is not effect:
            return
        if effect.status() == QSoundEffect.Status.Ready:
            self._retry_after.pop(filename, None)
            self._reported_errors.discard(filename)
            key = self._pending.pop(filename, None)
            if key is not None:
                self.play_for_key(key)
        elif effect.status() == QSoundEffect.Status.Error:
            self._pending.pop(filename, None)
            self._retry_after[filename] = monotonic() + self.RETRY_DELAY_SECONDS
            if filename not in self._reported_errors:
                self._reported_errors.add(filename)
                self.load_failed.emit(filename)

    def play_for_key(self, key):
        """Play the configured sound for a given key."""
        if not self.config.is_enabled():
            return

        cfg = self.config.get_key_config(key)
        filename = cfg["sound"]
        key_volume = cfg["volume"]
        global_volume = self.config.get_global_volume()

        effect = self._load(filename)

        # Loading is normal. Retry actual failures only, with a cooldown so
        # a missing/broken file cannot allocate a new player on every keypress.
        if effect.status() == QSoundEffect.Status.Error:
            if monotonic() < self._retry_after.get(filename, 0):
                return
            self._cache.pop(filename, None)
            effect.stop()
            effect.deleteLater()
            effect = self._load(filename)

        if effect.status() == QSoundEffect.Status.Ready:
            self._pending.pop(filename, None)
            effect.setVolume(global_volume * key_volume)
            effect.play()
        elif effect.status() == QSoundEffect.Status.Loading:
            self._pending[filename] = key

    def preload_defaults(self):
        """Pre-load default and mapped sounds to reduce first-play latency."""
        defaults = [
            self.config.get_default_sound(),
            "space_thock.wav",
            "enter_thud.wav",
            "backspace_tick.wav",
        ]
        mapping = self.config.data.get("key_mapping", {})
        for cfg in mapping.values():
            defaults.append(cfg.get("sound", self.config.get_default_sound()))

        for filename in set(defaults):
            self._load(filename)

    def refresh_cache(self):
        """Clear cache so new imports are picked up on next play."""
        effects = list(self._cache.values())
        self._cache.clear()
        self._pending.clear()
        self._retry_after.clear()
        self._reported_errors.clear()
        for effect in effects:
            effect.stop()
            effect.deleteLater()

    def shutdown(self):
        """Release all cached sound effects."""
        self.refresh_cache()
