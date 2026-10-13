from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from PySide6.QtCore import QObject, Signal, QCoreApplication, QEvent
from PySide6.QtMultimedia import QSoundEffect
from PySide6.QtTest import QTest
from shiboken6 import isValid

from core.audio_import import import_audio
import core.audio_engine as audio_module


@pytest.mark.parametrize("extension,format,subtype", [
    ("wav", "WAV", "FLOAT"), ("mp3", "MP3", "MPEG_LAYER_III"),
    ("ogg", "OGG", "VORBIS"), ("flac", "FLAC", "PCM_24"),
])
def test_import_formats_load_in_qt(tmp_path, extension, format, subtype):
    source = tmp_path / f"input.{extension}"
    destination = tmp_path / "sounds" / "output.wav"
    samples = 0.1 * np.sin(2 * np.pi * 440 * np.arange(4410) / 44100)
    sf.write(source, samples, 44100, format=format, subtype=subtype)
    original = source.read_bytes()
    import_audio(source, destination)
    info = sf.info(destination)
    assert (info.format, info.subtype, info.channels) == ("WAV", "PCM_16", 1)
    assert info.frames > 0
    assert source.read_bytes() == original
    effect = QSoundEffect()
    from PySide6.QtCore import QUrl
    effect.setSource(QUrl.fromLocalFile(str(destination)))
    for _ in range(200):
        if effect.status() in (QSoundEffect.Status.Ready, QSoundEffect.Status.Error):
            break
        QTest.qWait(10)
    assert effect.status() == QSoundEffect.Status.Ready
    effect.setVolume(0)
    effect.play()
    assert effect.isPlaying()
    effect.stop()
    effect.deleteLater()


@pytest.mark.parametrize("kind", ["corrupt", "empty", "multichannel"])
def test_failed_import_preserves_existing_file(tmp_path, kind):
    source = tmp_path / "bad.wav"
    destination = tmp_path / "existing.wav"
    destination.write_bytes(b"previous sound must survive")
    if kind == "corrupt":
        source.write_bytes(b"not an audio file")
    else:
        sf.write(source, np.zeros((0, 1) if kind == "empty" else (100, 3)), 44100)
    before = set(tmp_path.iterdir())
    with pytest.raises((ValueError, sf.SoundFileError)):
        import_audio(source, destination)
    assert destination.read_bytes() == b"previous sound must survive"
    assert set(tmp_path.iterdir()) == before


def test_reimport_same_path_and_stereo(tmp_path):
    path = tmp_path / "stereo.wav"
    sf.write(path, np.zeros((100, 2)), 48000, subtype="FLOAT")
    import_audio(path, path)
    info = sf.info(path)
    assert (info.subtype, info.channels, info.frames) == ("PCM_16", 2, 100)


class ControlledEffect(QObject):
    """Control load completion/error timing while using real Qt ownership."""
    statusChanged = Signal()
    Status = QSoundEffect.Status

    def __init__(self, parent=None):
        super().__init__(parent)
        self.state = self.Status.Loading
        self.plays = 0
        self.volume = None

    def setSource(self, source):
        self.source = source

    def status(self):
        return self.state

    def finish(self, state):
        self.state = state
        self.statusChanged.emit()

    def play(self):
        self.plays += 1

    def stop(self):
        pass

    def setVolume(self, volume):
        self.volume = volume


@pytest.fixture
def engine(monkeypatch, config):
    monkeypatch.setattr(audio_module, "QSoundEffect", ControlledEffect)
    instance = audio_module.AudioEngine(config)
    yield instance
    instance.shutdown()
    instance.deleteLater()


def test_loading_burst_reuses_player_and_does_not_clear_other_sounds(engine, config):
    engine.preload_defaults()
    other = engine._cache["enter_thud.wav"]
    for _ in range(1000):
        engine.play_for_key("a")
    effect = engine._cache["default_click.wav"]
    assert len(engine.findChildren(ControlledEffect)) == 4
    assert engine._cache["enter_thud.wav"] is other
    assert effect.plays == 0
    config.set_global_volume(0.25)
    effect.finish(ControlledEffect.Status.Ready)
    assert (effect.plays, effect.volume) == (1, 0.25)
    engine.play_for_key("a")
    assert effect.plays == 2


def test_disabled_during_loading_does_not_play(engine, config):
    engine.play_for_key("a")
    effect = engine._cache["default_click.wav"]
    config.set_enabled(False)
    effect.finish(ControlledEffect.Status.Ready)
    assert effect.plays == 0


def test_error_retry_is_bounded_and_releases_old_player(engine, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(audio_module, "monotonic", lambda: now[0])
    failures = []
    engine.load_failed.connect(failures.append)
    engine.play_for_key("a")
    old = engine._cache["default_click.wav"]
    old.finish(ControlledEffect.Status.Error)
    for _ in range(1000):
        engine.play_for_key("a")
    assert len(engine.findChildren(ControlledEffect)) == 1
    now[0] = 3.0
    engine.play_for_key("a")
    new = engine._cache["default_click.wav"]
    assert new is not old
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not isValid(old)
    new.finish(ControlledEffect.Status.Error)
    assert failures == ["default_click.wav"]


def test_cache_refresh_discards_pending_playback(engine):
    engine.play_for_key("a")
    old = engine._cache["default_click.wav"]
    engine.refresh_cache()
    old.finish(ControlledEffect.Status.Ready)
    assert old.plays == 0
    assert not engine._pending
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    assert not isValid(old)
