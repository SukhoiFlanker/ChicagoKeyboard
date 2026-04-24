"""Dashboard widget."""

import os
import shutil
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QSlider, QComboBox, QFileDialog, QDialog, QDialogButtonBox,
    QMessageBox, QScrollArea, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from core.config import CONFIGURABLE_KEYS


class KeyConfigDialog(QDialog):
    def __init__(self, key, config_manager, parent=None):
        super().__init__(parent)
        self.key = key
        self.config = config_manager
        self.setWindowTitle(f"Configure Key: {key.upper()}")
        self.setMinimumWidth(350)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        info = QLabel(f"Customizing sound for <b>{self.key.upper()}</b>")
        layout.addWidget(info)

        cfg = self.config.get_key_config(self.key)
        current_sound = cfg["sound"]
        current_vol = int(cfg["volume"] * 100)

        sound_layout = QHBoxLayout()
        sound_layout.addWidget(QLabel("Sound:"))
        self.sound_combo = QComboBox()
        self._refresh_sound_list(current_sound)
        sound_layout.addWidget(self.sound_combo, 1)
        layout.addLayout(sound_layout)

        import_btn = QPushButton("Import External Audio")
        import_btn.clicked.connect(self._import_audio)
        layout.addWidget(import_btn)

        vol_layout = QHBoxLayout()
        vol_layout.addWidget(QLabel("Volume:"))
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(current_vol)
        self.vol_label = QLabel(f"{current_vol}%")
        self.vol_slider.valueChanged.connect(lambda v: self.vol_label.setText(f"{v}%"))
        vol_layout.addWidget(self.vol_slider)
        vol_layout.addWidget(self.vol_label)
        layout.addLayout(vol_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel | QDialogButtonBox.Reset
        )
        buttons.button(QDialogButtonBox.Reset).setText("Reset to Default")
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
            "Audio Files (*.wav *.mp3 *.ogg *.flac);;All Files (*.*)"
        )
        if not path:
            return
        filename = os.path.basename(path)
        dest = self.config.resolve_sound_path(filename)
        if os.path.exists(dest):
            reply = QMessageBox.question(
                self, "File Exists", f"'{filename}' already exists. Overwrite?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return
        try:
            shutil.copy2(path, dest)
            self._refresh_sound_list(filename)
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
    """Button representing a single configurable key."""

    changed = Signal()

    def __init__(self, key, config_manager, parent=None):
        super().__init__(parent)
        self.key = key
        self.config = config_manager
        self.setMinimumSize(60, 50)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._update_style()
        self.clicked.connect(self._open_config)

    def _update_style(self):
        cfg = self.config.get_key_config(self.key)
        sound_name = cfg["sound"]
        vol = int(cfg["volume"] * 100)
        display_key = self._display_name()
        self.setText(f"{display_key}\n{sound_name}\n{vol}%")

    def _display_name(self):
        mapping = {
            'space': 'SPC',
            'enter': 'RET',
            'backspace': 'BSP',
            'tab': 'TAB',
            'shift': 'SFT',
            'ctrl': 'CTL',
            'alt': 'ALT',
            'up': 'UP',
            'down': 'DN',
            'left': 'LFT',
            'right': 'RGT',
            'comma': ',',
            'period': '.',
            'slash': '/',
            'semicolon': ';',
            'quote': "'",
            'minus': '-',
            'equal': '=',
            'bracketleft': '[',
            'bracketright': ']',
            'grave': '`',
            'backslash': '\\',
        }
        return mapping.get(self.key, self.key.upper())

        is_default = (
            self.config.get_default_sound() == sound_name
            and self.key not in self.config.data.get("key_mapping", {})
        )
        if is_default:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #f0f0f0;
                    border: 1px solid #ccc;
                    border-radius: 4px;
                    font-size: 10px;
                    color: #333;
                }
                QPushButton:hover {
                    background-color: #e0e8ff;
                    border: 1px solid #7aa7e8;
                }
            """)
        else:
            self.setStyleSheet("""
                QPushButton {
                    background-color: #d4edda;
                    border: 1px solid #28a745;
                    border-radius: 4px;
                    font-size: 10px;
                    color: #155724;
                }
                QPushButton:hover {
                    background-color: #c3e6cb;
                    border: 1px solid #1e7e34;
                }
            """)

    def _open_config(self):
        dlg = KeyConfigDialog(self.key, self.config, self)
        if dlg.exec() == QDialog.Accepted:
            self._update_style()
            self.changed.emit()


class Dashboard(QWidget):
    """Main dashboard for key sound configuration."""

    settings_changed = Signal()

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self.setWindowTitle("ChicagoKeyboard Dashboard")
        self.setMinimumSize(800, 600)
        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(16, 16, 16, 16)

        title = QLabel("ChicagoKeyboard Dashboard")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        controls = QHBoxLayout()

        self.toggle_btn = QPushButton("Disable Sounds" if self.config.is_enabled() else "Enable Sounds")
        self.toggle_btn.setCheckable(True)
        self.toggle_btn.setChecked(self.config.is_enabled())
        self.toggle_btn.clicked.connect(self._toggle_enabled)
        controls.addWidget(self.toggle_btn)

        controls.addStretch()

        controls.addWidget(QLabel("Global Volume:"))
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(int(self.config.get_global_volume() * 100))
        self.vol_slider.setFixedWidth(200)
        self.vol_slider.valueChanged.connect(self._on_global_volume_changed)
        controls.addWidget(self.vol_slider)

        self.vol_label = QLabel(f"{self.vol_slider.value()}%")
        controls.addWidget(self.vol_label)

        main_layout.addLayout(controls)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        grid = QGridLayout(container)
        grid.setSpacing(8)

        for i, key in enumerate(CONFIGURABLE_KEYS):
            btn = KeyButton(key, self.config)
            btn.changed.connect(self.settings_changed.emit)
            row = i // 10
            col = i % 10
            grid.addWidget(btn, row, col)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        legend = QLabel(
            "<b>Legend:</b> Gray = Default sound &nbsp;&nbsp; Green = Custom sound &nbsp;&nbsp; "
            "Click any key to customize its audio, volume, or import a new file."
        )
        legend.setWordWrap(True)
        main_layout.addWidget(legend)

    def _toggle_enabled(self):
        enabled = self.toggle_btn.isChecked()
        self.config.set_enabled(enabled)
        self.toggle_btn.setText("Disable Sounds" if enabled else "Enable Sounds")
        self.settings_changed.emit()

    def _on_global_volume_changed(self, value):
        self.config.set_global_volume(value / 100.0)
        self.vol_label.setText(f"{value}%")
        self.settings_changed.emit()
