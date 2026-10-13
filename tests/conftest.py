import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QCoreApplication, QEvent

from core.config import ConfigManager


@pytest.fixture(scope="session")
def app():
    application = QApplication.instance() or QApplication([])
    application.setQuitOnLastWindowClosed(False)
    yield application


@pytest.fixture
def config(tmp_path):
    sounds = tmp_path / "sounds"
    sounds.mkdir()
    return ConfigManager(str(tmp_path / "config.json"), str(sounds))


@pytest.fixture(autouse=True)
def cleanup_qt(app):
    yield
    QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
