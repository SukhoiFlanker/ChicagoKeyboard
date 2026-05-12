"""
Audio engine using PySide6.QtMultimedia.QSoundEffect.
Loads sounds into memory for low-latency playback.
"""

from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtCore import QUrl, QObject


class AudioEngine(QObject):
    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self._cache = {}   # filename -> QSoundEffect

    def _load(self, filename):
        """Load a sound file into cache."""
        if filename in self._cache:
            return self._cache[filename]

        path = self.config.resolve_sound_path(filename)
        effect = QSoundEffect(self)
        effect.setSource(QUrl.fromLocalFile(path))
        # QSoundEffect loads asynchronously by default, but for local small WAVs
        # it is usually fast enough. We do not block here.
        self._cache[filename] = effect
        return effect

    def play_for_key(self, key):
        """Play the configured sound for a given key."""
        if not self.config.is_enabled():
            return

        cfg = self.config.get_key_config(key)
        filename = cfg["sound"]
        key_volume = cfg["volume"]
        global_volume = self.config.get_global_volume()

        effect = self._load(filename)

        # QSoundEffect can enter Error state or its backend can die after
        # prolonged use. If it's not healthy, discard and rebuild.
        if not effect.isLoaded() or effect.status() == QSoundEffect.Status.Error:
            self._cache.pop(filename, None)
            effect = self._load(filename)

        if effect.isLoaded() and effect.status() != QSoundEffect.Status.Error:
            effect.setVolume(global_volume * key_volume)
            effect.play()
        else:
            # Nuclear option: the whole audio backend may be stuck.
            # Wipe the cache and try one last time.
            self.refresh_cache()
            effect = self._load(filename)
            if effect.isLoaded():
                effect.setVolume(global_volume * key_volume)
                effect.play()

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
        for effect in self._cache.values():
            effect.stop()
            effect.deleteLater()
        self._cache.clear()

    def shutdown(self):
        """Release all cached sound effects."""
        for effect in self._cache.values():
            effect.stop()
            effect.deleteLater()
        self._cache.clear()
