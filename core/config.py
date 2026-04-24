"""
Configuration manager for ChicagoKeyboard.
Handles loading/saving of key-to-sound mappings, volumes, and global settings.
"""

import json
import os


DEFAULT_CONFIG = {
    "enabled": True,
    "global_volume": 0.5,
    "default_sound": "default_click.wav",
    "key_mapping": {
        "space": {"sound": "space_thock.wav", "volume": 1.0},
        "enter": {"sound": "enter_thud.wav", "volume": 1.0},
        "backspace": {"sound": "backspace_tick.wav", "volume": 1.0},
    }
}

# Keys that users can customize in the dashboard (a representative set)
CONFIGURABLE_KEYS = [
    "a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m",
    "n", "o", "p", "q", "r", "s", "t", "u", "v", "w", "x", "y", "z",
    "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
    "space", "enter", "backspace", "tab", "shift", "ctrl", "alt",
    "up", "down", "left", "right", "comma", "period", "slash",
    "semicolon", "quote", "minus", "equal", "bracketleft", "bracketright",
    "grave", "backslash",
]


class ConfigManager:
    def __init__(self, config_path, sounds_dir):
        self.config_path = config_path
        self.sounds_dir = sounds_dir
        self.data = {}
        self.load()

    def load(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                # Merge with defaults to ensure all keys exist
                self.data = self._merge_defaults(loaded)
            except (json.JSONDecodeError, IOError):
                self.data = self._deep_copy(DEFAULT_CONFIG)
                self.save()
        else:
            self.data = self._deep_copy(DEFAULT_CONFIG)
            self.save()

    def save(self):
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=4, ensure_ascii=False)

    def _deep_copy(self, obj):
        return json.loads(json.dumps(obj))

    def _merge_defaults(self, loaded):
        merged = self._deep_copy(DEFAULT_CONFIG)
        for key in ["enabled", "global_volume", "default_sound"]:
            if key in loaded:
                merged[key] = loaded[key]
        if "key_mapping" in loaded and isinstance(loaded["key_mapping"], dict):
            merged["key_mapping"].update(loaded["key_mapping"])
        return merged

    def is_enabled(self):
        return self.data.get("enabled", True)

    def set_enabled(self, value):
        self.data["enabled"] = bool(value)
        self.save()

    def get_global_volume(self):
        return self.data.get("global_volume", 0.5)

    def set_global_volume(self, value):
        self.data["global_volume"] = max(0.0, min(1.0, float(value)))
        self.save()

    def get_default_sound(self):
        return self.data.get("default_sound", "default_click.wav")

    def set_default_sound(self, filename):
        self.data["default_sound"] = filename
        self.save()

    def get_key_config(self, key):
        """Return dict with 'sound' and 'volume' for a given key. Falls back to default."""
        mapping = self.data.get("key_mapping", {})
        if key in mapping:
            cfg = mapping[key].copy()
            if "sound" not in cfg:
                cfg["sound"] = self.get_default_sound()
            if "volume" not in cfg:
                cfg["volume"] = 1.0
            return cfg
        return {"sound": self.get_default_sound(), "volume": 1.0}

    def set_key_config(self, key, sound_filename, volume=1.0):
        if "key_mapping" not in self.data:
            self.data["key_mapping"] = {}
        self.data["key_mapping"][key] = {
            "sound": os.path.basename(sound_filename),
            "volume": max(0.0, min(1.0, float(volume)))
        }
        self.save()

    def reset_key(self, key):
        if key in self.data.get("key_mapping", {}):
            del self.data["key_mapping"][key]
            self.save()

    def get_available_sounds(self):
        """Return list of available sound filenames in the sounds directory."""
        if not os.path.isdir(self.sounds_dir):
            return []
        return [f for f in os.listdir(self.sounds_dir) if f.lower().endswith(('.wav', '.mp3', '.ogg', '.flac'))]

    def resolve_sound_path(self, filename):
        return os.path.join(self.sounds_dir, filename)
