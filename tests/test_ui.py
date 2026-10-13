from pathlib import Path
from unittest.mock import Mock

import numpy as np
import soundfile as sf
from PySide6.QtCore import QObject, Signal, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QSystemTrayIcon, QFileDialog, QMessageBox

from ui.dashboard import KeyButton, KeyConfigDialog, Dashboard
from ui.main_window import MainWindow


def test_highlights_keep_one_timer_and_restore_style(config):
    button = KeyButton("a", config)
    original = button.styleSheet()
    for _ in range(10000):
        button.highlight()
    assert len(button.findChildren(QTimer)) == 1
    assert button.styleSheet() != original
    QTest.qWait(button.HIGHLIGHT_DURATION_MS + 80)
    assert button.styleSheet() == original
    button.deleteLater()


def test_close_hides_to_tray_and_can_reopen(config, monkeypatch):
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)
    window = MainWindow(config)
    closed, hidden = Mock(), Mock()
    window.close_requested.connect(closed)
    window.hidden_to_tray.connect(hidden)
    window.show()
    event = QCloseEvent()
    window.closeEvent(event)
    assert not event.isAccepted()
    assert not window.isVisible()
    closed.assert_not_called()
    hidden.assert_called_once()
    window.show()
    assert window.isVisible()
    window.hide()
    window.deleteLater()


def test_close_without_tray_requests_exit(config, monkeypatch):
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", lambda: False)
    window = MainWindow(config)
    closed = Mock()
    window.close_requested.connect(closed)
    event = QCloseEvent()
    window.closeEvent(event)
    assert event.isAccepted()
    closed.assert_called_once()
    window.deleteLater()


def test_import_notifies_even_when_dialog_is_cancelled(config, tmp_path, monkeypatch):
    source = tmp_path / "click.flac"
    sf.write(source, np.zeros(100), 44100)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(source), ""))
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    dialog = KeyConfigDialog("a", config)
    changed = Mock()
    dialog.sounds_changed.connect(changed)
    dialog._import_audio()
    dialog.reject()
    changed.assert_called_once()
    assert sf.info(Path(config.sounds_dir) / "click.wav").subtype == "PCM_16"
    assert config.get_key_config("a")["sound"] == "default_click.wav"
    dialog.deleteLater()


def test_import_collision_confirmation_uses_converted_filename(config, tmp_path, monkeypatch):
    source = tmp_path / "click.mp3"
    destination = Path(config.sounds_dir) / "click.wav"
    destination.write_bytes(b"keep me")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(source), ""))
    question = Mock(return_value=QMessageBox.No)
    monkeypatch.setattr(QMessageBox, "question", question)
    dialog = KeyConfigDialog("a", config)
    dialog._import_audio()
    assert "click.wav" in question.call_args.args[2]
    assert destination.read_bytes() == b"keep me"
    dialog.deleteLater()


def test_arrow_settings_and_imports_notify_dashboard(config):
    dashboard = Dashboard(config)
    changed, imported = Mock(), Mock()
    dashboard.settings_changed.connect(changed)
    dashboard.sounds_changed.connect(imported)
    dashboard._arrow_up.changed.emit()
    dashboard._arrow_up.sounds_changed.emit()
    changed.assert_called_once()
    imported.assert_called_once()
    dashboard.deleteLater()


def test_controller_tray_reopen_and_quit_clean_up(app, config, monkeypatch):
    import main

    class Listener(QObject):
        key_pressed = Signal(str)

        def __init__(self):
            super().__init__()
            self.running = False

        def start(self):
            self.running = True

        def stop(self):
            self.running = False

        def join(self, timeout=None):
            pass

    config.set_global_volume(0)
    monkeypatch.setattr(main, "KeyListener", Listener)
    monkeypatch.setattr(main, "get_app_data_dir", lambda: str(Path(config.config_path).parent))
    monkeypatch.setattr(main.AppController, "_setup_signal_handlers", lambda self: None)
    monkeypatch.setattr(QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)
    controller = main.AppController()
    initial = dict(controller.audio._cache)
    controller._on_settings_changed()
    assert controller.audio._cache == initial
    controller._on_sounds_changed()
    assert all(controller.audio._cache[name] is not old for name, old in initial.items())
    controller.window.close()
    assert not controller.window.isVisible()
    assert controller.listener.running
    assert not controller._shutting_down
    controller.tray.dashboard_action.trigger()
    assert controller.window.isVisible()
    QTimer.singleShot(0, controller.tray.quit_action.trigger)
    app.exec()
    assert controller._shutting_down
    assert not controller.listener.running
    assert not controller.audio._cache
    assert not controller.tray.isVisible()
    controller.window.hide()
    controller.window.deleteLater()
    controller.tray.deleteLater()
    controller.audio.deleteLater()
    controller.listener.deleteLater()
    controller.deleteLater()
