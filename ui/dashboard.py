"""Dashboard widget with clean, minimal light theme."""

import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QSlider, QComboBox, QFileDialog, QDialog, QDialogButtonBox,
    QMessageBox, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont

from core.config import CONFIGURABLE_KEYS
from core.audio_import import import_audio


# ── Global Clean Light Styles ──
STYLE_SHEET = """
QWidget {
    background-color: #f5f5f7;
    color: #1d1d1f;
    font-family: "Segoe UI", "Microsoft YaHei", "SF Pro Display", sans-serif;
    font-size: 13px;
}

QDialog {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 10px;
}

QPushButton {
    background-color: #0071e3;
    border: none;
    border-radius: 6px;
    padding: 8px 16px;
    color: #ffffff;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #0077ed;
}
QPushButton:pressed {
    background-color: #0068d1;
}

QPushButton:disabled {
    background-color: #d2d2d7;
    color: #86868b;
}

QComboBox {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 6px;
    padding: 6px 10px;
    color: #1d1d1f;
    min-width: 140px;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #1d1d1f;
    selection-background-color: #0071e3;
    selection-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 6px;
    padding: 4px;
}

QSlider::groove:horizontal {
    height: 4px;
    background: #d2d2d7;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #0071e3;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 16px;
    height: 16px;
    margin: -6px 0;
    background: #ffffff;
    border: 1px solid #c2c2c7;
    border-radius: 8px;
}
QSlider::handle:horizontal:hover {
    border: 1px solid #0071e3;
}

QLabel {
    color: #1d1d1f;
}

QScrollArea {
    border: none;
    background-color: transparent;
}

QMessageBox {
    background-color: #ffffff;
}
QMessageBox QLabel {
    color: #1d1d1f;
}
"""


class KeyConfigDialog(QDialog):
    sounds_changed = Signal()

    def __init__(self, key, config_manager, parent=None):
        super().__init__(parent)
        self.key = key
        self.config = config_manager
        self.setWindowTitle(f"Configure Key: {key.upper()}")
        self.setMinimumWidth(420)
        self.setStyleSheet(STYLE_SHEET)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        info = QLabel(f"Configure <span style='color:#0071e3; font-weight:600;'>{self.key.upper()}</span>")
        info_font = QFont()
        info_font.setPointSize(16)
        info_font.setWeight(QFont.DemiBold)
        info.setFont(info_font)
        layout.addWidget(info)

        desc = QLabel("Choose a sound and adjust volume for this key.")
        desc.setStyleSheet("color:#86868b; margin-bottom:4px;")
        layout.addWidget(desc)

        cfg = self.config.get_key_config(self.key)
        current_sound = cfg["sound"]
        current_vol = int(cfg["volume"] * 100)

        # Sound selection
        sound_row = QHBoxLayout()
        sound_lbl = QLabel("Sound")
        sound_lbl.setStyleSheet("color:#86868b; font-weight:500; min-width:60px;")
        sound_row.addWidget(sound_lbl)
        self.sound_combo = QComboBox()
        self._refresh_sound_list(current_sound)
        sound_row.addWidget(self.sound_combo, 1)
        layout.addLayout(sound_row)

        # Import button
        import_btn = QPushButton("Import Audio…")
        import_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f7;
                color: #1d1d1f;
                border: 1px solid #d2d2d7;
                border-radius: 6px;
                padding: 8px;
                font-weight: 500;
            }
            QPushButton:hover { background-color: #e8e8ed; }
        """)
        import_btn.clicked.connect(self._import_audio)
        layout.addWidget(import_btn)

        layout.addSpacing(8)

        # Volume row
        vol_row = QHBoxLayout()
        vol_lbl = QLabel("Volume")
        vol_lbl.setStyleSheet("color:#86868b; font-weight:500; min-width:60px;")
        vol_row.addWidget(vol_lbl)
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(current_vol)
        self.vol_label = QLabel(f"{current_vol}%")
        self.vol_label.setStyleSheet("font-weight:600; color:#0071e3; min-width:40px;")
        self.vol_slider.valueChanged.connect(lambda v: self.vol_label.setText(f"{v}%"))
        vol_row.addWidget(self.vol_slider)
        vol_row.addWidget(self.vol_label)
        layout.addLayout(vol_row)

        layout.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel | QDialogButtonBox.Reset
        )
        buttons.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f7;
                color: #1d1d1f;
                border: 1px solid #d2d2d7;
                border-radius: 6px;
                padding: 8px 18px;
                font-weight: 500;
            }
            QPushButton:hover { background-color: #e8e8ed; }
        """)
        save_btn = buttons.button(QDialogButtonBox.Save)
        save_btn.setText("Save")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #0071e3;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 8px 18px;
                font-weight: 500;
            }
            QPushButton:hover { background-color: #0077ed; }
        """)
        buttons.button(QDialogButtonBox.Reset).setText("Reset")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Reset).clicked.connect(self._on_reset)
        layout.addWidget(buttons)

    def _refresh_sound_list(self, select_filename=None):
        self.sound_combo.clear()
        sounds = self.config.get_available_sounds()
        for s in sorted(sounds):
            self.sound_combo.addItem(s, s)
        if select_filename:
            idx = self.sound_combo.findData(select_filename)
            if idx >= 0:
                self.sound_combo.setCurrentIndex(idx)

    def _import_audio(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Audio File", "",
            "Audio Files (*.wav *.mp3 *.ogg *.flac)"
        )
        if not path:
            return
        filename = os.path.splitext(os.path.basename(path))[0] + ".wav"
        dest = self.config.resolve_sound_path(filename)
        if os.path.exists(dest):
            reply = QMessageBox.question(
                self, "File Exists", f"'{filename}' already exists. Overwrite?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return
        try:
            import_audio(path, dest)
            self._refresh_sound_list(filename)
            self.sounds_changed.emit()
            QMessageBox.information(self, "Success", f"Imported '{filename}' successfully.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to import file:\n{e}")

    def _on_save(self):
        sound = self.sound_combo.currentData()
        if not sound:
            QMessageBox.warning(self, "Warning", "Please select a sound.")
            return
        volume = self.vol_slider.value() / 100.0
        self.config.set_key_config(self.key, sound, volume)
        self.accept()

    def _on_reset(self):
        self.config.reset_key(self.key)
        self.accept()


class KeyButton(QPushButton):
    """Clean, minimal key button. Shows only key name; hover reveals config."""

    changed = Signal()
    sounds_changed = Signal()

    HIGHLIGHT_DURATION_MS = 120

    def __init__(self, key, config_manager, width_factor=1, parent=None):
        super().__init__(parent)
        self.key = key
        self.config = config_manager
        self.width_factor = width_factor
        self.setMinimumSize(int(44 * width_factor), 48)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(False)
        self._highlight_timer = QTimer(self)
        self._highlight_timer.setSingleShot(True)
        self._highlight_timer.timeout.connect(self._update_style)
        self._update_style()
        self.clicked.connect(self._open_config)

    def _is_default(self):
        cfg = self.config.get_key_config(self.key)
        return (
            self.config.get_default_sound() == cfg["sound"]
            and self.key not in self.config.data.get("key_mapping", {})
        )

    def _update_style(self):
        display_key = self._display_name()
        self.setText(display_key)

        if self._is_default():
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: #ffffff;
                    border: 1px solid #d2d2d7;
                    border-radius: 6px;
                    font-size: 12px;
                    font-weight: 500;
                    color: #1d1d1f;
                    padding: 4px;
                    min-height: 44px;
                }}
                QPushButton:hover {{
                    background-color: #f5f5f7;
                    border: 1px solid #0071e3;
                    color: #0071e3;
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background-color: #e8f4fd;
                    border: 1px solid #0071e3;
                    border-radius: 6px;
                    font-size: 12px;
                    font-weight: 600;
                    color: #0071e3;
                    padding: 4px;
                    min-height: 44px;
                }}
                QPushButton:hover {{
                    background-color: #0071e3;
                    color: #ffffff;
                }}
            """)

        self.setToolTip(self._tooltip_text())

    def highlight(self):
        """Temporarily highlight this key to show it was physically pressed."""
        # Use a bold highlight colour – solid blue with white text
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: #0071e3;
                border: 2px solid #005bb5;
                border-radius: 6px;
                font-size: 12px;
                font-weight: 700;
                color: #ffffff;
                padding: 4px;
                min-height: 44px;
            }}
        """)

        # Restart the same timer; child QObjects otherwise accumulate forever.
        self._highlight_timer.start(self.HIGHLIGHT_DURATION_MS)

    def _tooltip_text(self):
        cfg = self.config.get_key_config(self.key)
        vol = int(cfg["volume"] * 100)
        return f"Key: {self.key.upper()}\nSound: {cfg['sound']}\nVolume: {vol}%"

    def _display_name(self):
        mapping = {
            'space': 'Space', 'enter': 'Enter', 'backspace': 'Backspace',
            'tab': 'Tab', 'shift': 'Shift', 'ctrl': 'Ctrl', 'alt': 'Alt',
            'up': '↑', 'down': '↓', 'left': '←', 'right': '→',
            'comma': ',', 'period': '.', 'slash': '/',
            'semicolon': ';', 'quote': "'",
            'minus': '-', 'equal': '=',
            'bracketleft': '[', 'bracketright': ']',
            'grave': '`', 'backslash': '\\',
        }
        return mapping.get(self.key, self.key.upper())

    def _open_config(self):
        dlg = KeyConfigDialog(self.key, self.config, self)
        dlg.sounds_changed.connect(self.sounds_changed.emit)
        if dlg.exec() == QDialog.Accepted:
            self._update_style()
            self.changed.emit()
        dlg.deleteLater()


# Realistic keyboard row definitions (each row: list of (key, width_factor))
KEYBOARD_ROWS = [
    [
        ("grave", 1), ("1", 1), ("2", 1), ("3", 1), ("4", 1),
        ("5", 1), ("6", 1), ("7", 1), ("8", 1), ("9", 1),
        ("0", 1), ("minus", 1), ("equal", 1), ("backspace", 2),
    ],
    [
        ("tab", 1.5), ("q", 1), ("w", 1), ("e", 1), ("r", 1),
        ("t", 1), ("y", 1), ("u", 1), ("i", 1), ("o", 1),
        ("p", 1), ("bracketleft", 1), ("bracketright", 1), ("backslash", 1.5),
    ],
    [
        ("ctrl", 1.8), ("a", 1), ("s", 1), ("d", 1), ("f", 1),
        ("g", 1), ("h", 1), ("j", 1), ("k", 1), ("l", 1),
        ("semicolon", 1), ("quote", 1), ("enter", 2.2),
    ],
    [
        ("shift", 2.4), ("z", 1), ("x", 1), ("c", 1), ("v", 1),
        ("b", 1), ("n", 1), ("m", 1), ("comma", 1), ("period", 1),
        ("slash", 1), ("shift", 2.6),
    ],
    [
        ("ctrl", 1.3), ("alt", 1.3), ("space", 6.4), ("alt", 1.3), ("ctrl", 1.3),
    ],
]


def _row_keys_set():
    """Return set of keys that appear in KEYBOARD_ROWS."""
    s = set()
    for row in KEYBOARD_ROWS:
        for key, _ in row:
            s.add(key)
    return s


class Dashboard(QWidget):
    """Main dashboard for key sound configuration."""

    settings_changed = Signal()
    sounds_changed = Signal()

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self.setWindowTitle("ChicagoKeyboard")
        self.setMinimumSize(780, 520)
        self.setStyleSheet(STYLE_SHEET)
        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # ── Header ──
        header = QWidget()
        header.setStyleSheet("background-color: #ffffff; border-bottom: 1px solid #e8e8ed;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 16, 24, 16)
        header_layout.setSpacing(16)

        title = QLabel("ChicagoKeyboard")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setWeight(QFont.DemiBold)
        title.setFont(title_font)
        header_layout.addWidget(title)

        header_layout.addStretch()

        # Global volume in header
        vol_lbl = QLabel("Volume")
        vol_lbl.setStyleSheet("color:#86868b; font-weight:500;")
        header_layout.addWidget(vol_lbl)

        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(int(self.config.get_global_volume() * 100))
        self.vol_slider.setFixedWidth(140)
        self.vol_slider.valueChanged.connect(self._on_global_volume_changed)
        header_layout.addWidget(self.vol_slider)

        self.vol_label = QLabel(f"{self.vol_slider.value()}%")
        self.vol_label.setStyleSheet("font-weight:600; color:#0071e3; min-width:36px;")
        header_layout.addWidget(self.vol_label)

        # Toggle button
        self.toggle_btn = QPushButton("On" if self.config.is_enabled() else "Off")
        self.toggle_btn.setCheckable(True)
        self.toggle_btn.setChecked(self.config.is_enabled())
        self.toggle_btn.clicked.connect(self._toggle_enabled)
        self.toggle_btn.setFixedWidth(64)
        self._update_toggle_style()
        header_layout.addWidget(self.toggle_btn)

        main_layout.addWidget(header)

        # ── Content area ──
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(24, 24, 24, 24)

        # Subtitle
        subtitle = QLabel("Click any key to customize its sound and volume.")
        subtitle.setStyleSheet("color:#86868b; font-size: 13px;")
        content_layout.addWidget(subtitle)

        # ── Keyboard ──
        keyboard_card = QFrame()
        keyboard_card.setStyleSheet("""
            QFrame {
                background-color: #ffffff;
                border: 1px solid #e8e8ed;
                border-radius: 12px;
            }
        """)
        keyboard_layout = QVBoxLayout(keyboard_card)
        keyboard_layout.setSpacing(8)
        keyboard_layout.setContentsMargins(20, 20, 20, 20)

        # Arrow keys row (separate small row)
        arrow_row_widget = QWidget()
        arrow_row_layout = QHBoxLayout(arrow_row_widget)
        arrow_row_layout.setSpacing(8)
        arrow_row_layout.setContentsMargins(0, 0, 0, 0)
        arrow_row_layout.addStretch()

        arrow_container = QWidget()
        arrow_grid = QGridLayout(arrow_container)
        arrow_grid.setSpacing(6)
        arrow_grid.setContentsMargins(0, 0, 0, 0)
        self._arrow_up = KeyButton("up", self.config, 1, self)
        self._arrow_left = KeyButton("left", self.config, 1, self)
        self._arrow_down = KeyButton("down", self.config, 1, self)
        self._arrow_right = KeyButton("right", self.config, 1, self)

        arrow_grid.addWidget(self._arrow_up, 0, 1)
        arrow_grid.addWidget(self._arrow_left, 1, 0)
        arrow_grid.addWidget(self._arrow_down, 1, 1)
        arrow_grid.addWidget(self._arrow_right, 1, 2)
        arrow_row_layout.addWidget(arrow_container)

        # Main keyboard rows
        self.key_buttons = []
        self._key_map = {}
        for row_def in KEYBOARD_ROWS:
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setSpacing(6)
            row_layout.setContentsMargins(0, 0, 0, 0)
            for key, wf in row_def:
                btn = KeyButton(key, self.config, wf, self)
                btn.changed.connect(self.settings_changed.emit)
                btn.sounds_changed.connect(self.sounds_changed.emit)
                self.key_buttons.append(btn)
                self._key_map[key] = btn
                row_layout.addWidget(btn, int(wf * 10))
            keyboard_layout.addWidget(row_widget)

        # Register arrow keys in the lookup map for highlight feedback
        self._key_map["up"] = self._arrow_up
        self._key_map["left"] = self._arrow_left
        self._key_map["down"] = self._arrow_down
        self._key_map["right"] = self._arrow_right
        for btn in (self._arrow_up, self._arrow_left, self._arrow_down, self._arrow_right):
            btn.changed.connect(self.settings_changed.emit)
            btn.sounds_changed.connect(self.sounds_changed.emit)

        keyboard_layout.addWidget(arrow_row_widget)
        content_layout.addWidget(keyboard_card)

        # Legend
        legend = QLabel(
            "<span style='display:inline-block; width:8px; height:8px; background:#d2d2d7; border-radius:2px; margin-right:4px;'></span> Default &nbsp;&nbsp;"
            "<span style='display:inline-block; width:8px; height:8px; background:#0071e3; border-radius:2px; margin-right:4px;'></span> Custom"
        )
        legend.setStyleSheet("color:#86868b; font-size: 12px;")
        legend.setAlignment(Qt.AlignCenter)
        content_layout.addWidget(legend)

        content_layout.addStretch()
        main_layout.addWidget(content)

    def _update_toggle_style(self):
        if self.toggle_btn.isChecked():
            self.toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #0071e3;
                    color: #ffffff;
                    border: none;
                    border-radius: 16px;
                    padding: 6px 12px;
                    font-weight: 600;
                    font-size: 12px;
                }
                QPushButton:hover { background-color: #0077ed; }
            """)
        else:
            self.toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #e8e8ed;
                    color: #1d1d1f;
                    border: none;
                    border-radius: 16px;
                    padding: 6px 12px;
                    font-weight: 600;
                    font-size: 12px;
                }
                QPushButton:hover { background-color: #d2d2d7; }
            """)

    def _toggle_enabled(self):
        enabled = self.toggle_btn.isChecked()
        self.config.set_enabled(enabled)
        self.toggle_btn.setText("On" if enabled else "Off")
        self._update_toggle_style()
        self.settings_changed.emit()

    def _on_global_volume_changed(self, value):
        self.config.set_global_volume(value / 100.0)
        self.vol_label.setText(f"{value}%")
        self.settings_changed.emit()

    def highlight_key(self, key_name):
        """Highlight the visual key that corresponds to a physical key press."""
        btn = self._key_map.get(key_name)
        if btn is not None:
            btn.highlight()
