#!/usr/bin/env python3
"""
Build script for ChicagoKeyboard.
Generates an optimized PyInstaller package.

Usage:
    python build.py              # onedir mode (recommended, fast startup)
    python build.py --onefile    # single-file mode (portable)
    python build.py --clean      # remove old build artifacts first
"""

import sys
import os
import shutil
import subprocess


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_DIR)

ICON_PATH = os.path.join(PROJECT_DIR, "resources", "app_icon.ico")
RESOURCES_DIR = os.path.join(PROJECT_DIR, "resources")

# Modules that PySide6 ships but this app does not need.
# Removing them shrinks the bundle significantly.
PYSIDE6_EXCLUDES = [
    "PySide6.Qt3DCore",
    "PySide6.Qt3DExtras",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DRender",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtGraphs",
    "PySide6.QtLocation",
    "PySide6.QtMultimediaWidgets",
    # NOTE: QtNetwork is kept because QtMultimedia depends on it.
    # "PySide6.QtNetwork",
    "PySide6.QtPositioning",
    "PySide6.QtQuick",
    "PySide6.QtQuick3D",
    "PySide6.QtRemoteObjects",
    "PySide6.QtScxml",
    "PySide6.QtSensors",
    "PySide6.QtSerialBus",
    "PySide6.QtSerialPort",
    "PySide6.QtSpatialAudio",
    "PySide6.QtSql",
    "PySide6.QtStateMachine",
    "PySide6.QtSvgWidgets",
    "PySide6.QtTest",
    "PySide6.QtTextToSpeech",
    "PySide6.QtWebChannel",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebSockets",
    "PySide6.QtXml",
]


def clean():
    """Remove old build artifacts."""
    for name in ["build", "dist", "__pycache__"]:
        path = os.path.join(PROJECT_DIR, name)
        if os.path.isdir(path):
            shutil.rmtree(path)
            print(f"  Removed {name}/")
    for f in os.listdir(PROJECT_DIR):
        if f.endswith(".spec"):
            os.remove(os.path.join(PROJECT_DIR, f))
            print(f"  Removed {f}")
    print("Cleaned old build artifacts.")


def _base_cmd():
    """Return the common PyInstaller arguments."""
    # Windows separator for --add-data
    add_data_sep = ";"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name", "ChicagoKeyboard",
        "--icon", ICON_PATH,
        "--add-data", f"{RESOURCES_DIR}{add_data_sep}resources",
        "--hidden-import", "pynput.keyboard._win32",
        "--hidden-import", "pynput.mouse._win32",
        "--runtime-hook", os.path.join(PROJECT_DIR, "hook_set_appid.py"),
    ]

    for mod in PYSIDE6_EXCLUDES:
        cmd.extend(["--exclude-module", mod])

    return cmd


def _build_env():
    """Prefer Windows DLLs over same-named libraries from unrelated tools."""
    env = os.environ.copy()
    if sys.platform == "win32":
        system_root = env.get("SystemRoot", r"C:\Windows")
        system32 = os.path.join(system_root, "System32")
        # Qt can use Windows' ICU. A foreign icuuc.dll on PATH (for example
        # from Poppler) has a different ABI and breaks the packaged app.
        env["PATH"] = system32 + os.pathsep + env.get("PATH", "")
    return env


def build_onedir():
    """Build in onedir mode (recommended).

    Pros:
      - Fast startup (no self-extraction step).
      - Clean process tree (no bootloader + child process).
      - Easier to inspect bundled files.
    """
    cmd = _base_cmd() + ["main.py"]
    print("Building ChicagoKeyboard (onedir mode)...")
    print(" ".join(cmd))
    subprocess.run(cmd, check=True, env=_build_env())

    exe_path = os.path.join(PROJECT_DIR, "dist", "ChicagoKeyboard", "ChicagoKeyboard.exe")
    print(f"\nDone! Output: dist/ChicagoKeyboard/")
    print(f"Executable: {exe_path}")

    # Print size info
    if os.path.exists(exe_path):
        size = os.path.getsize(exe_path)
        print(f"Size: {size / 1024 / 1024:.1f} MB")


def build_onefile():
    """Build in onefile mode (portable single .exe).

    Cons:
      - Slower startup (needs to unpack to a temp folder on every launch).
      - Slightly larger file because of the self-extraction stub.
      - Antivirus heuristics sometimes flag onefile executables.
    """
    cmd = _base_cmd() + ["--onefile", "main.py"]
    print("Building ChicagoKeyboard (onefile mode)...")
    print(" ".join(cmd))
    subprocess.run(cmd, check=True, env=_build_env())

    exe_path = os.path.join(PROJECT_DIR, "dist", "ChicagoKeyboard.exe")
    print(f"\nDone! Output: dist/ChicagoKeyboard.exe")

    if os.path.exists(exe_path):
        size = os.path.getsize(exe_path)
        print(f"Size: {size / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    if "--clean" in sys.argv:
        clean()

    if "--onefile" in sys.argv:
        build_onefile()
    else:
        build_onedir()
