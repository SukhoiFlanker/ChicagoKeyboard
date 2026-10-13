# ChicagoKeyboard

A desktop typing sound feedback application for Windows. Every physical keypress plays a customizable sound, with a real-time visual keyboard that lights up as you type.

![UI Preview](resources/app_icon.ico)

## Features

- **Typing sound feedback**: Plays a unique sound on every keypress via a global keyboard hook.
- **Real-time visual keyboard**: The on-screen keyboard highlights each key as you physically press it.
- **Per-key customization**: Assign different audio files and volumes to individual keys.
- **Import external audio**: Decode mono/stereo `.wav`, `.mp3`, `.ogg`, or `.flac` files to 16-bit PCM WAV for low-latency playback. Invalid or empty files are rejected without replacing an existing sound.
- **System tray**: Runs quietly in the background; open the Dashboard anytime from the tray icon.
- **Global volume control**: Adjust overall loudness without changing per-key settings.
- **Clean, minimal UI**: Light theme with a realistic keyboard layout and hover tooltips.
- **Single instance**: Prevents multiple copies from running at the same time.

## Project Structure

```
ChicagoKeyboard/
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── build.py                 # PyInstaller build script
├── generate_icon.py         # Generates the application icon
├── hook_set_appid.py        # Runtime hook for Windows taskbar icon
├── core/                    # Backend modules
│   ├── __init__.py
│   ├── config.py            # Configuration management
│   ├── audio_engine.py      # Low-latency audio playback (Qt Multimedia)
│   ├── audio_import.py      # Validated audio conversion to PCM WAV
│   ├── key_listener.py      # Global keyboard listener (pynput)
│   └── sound_generator.py   # Generates default WAV sounds
├── ui/                      # Frontend modules
│   ├── __init__.py
│   ├── main_window.py       # Main window wrapper
│   ├── dashboard.py         # Keyboard grid, settings UI, visual feedback
│   └── tray_icon.py         # System tray icon and menu
└── resources/
    ├── app_icon.ico         # Application icon
    └── sounds/              # Default audio files
```

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run from source:
   ```bash
   python main.py
   ```

3. Build Windows executable:
   ```bash
   pip install pyinstaller
   # Recommended: onedir mode (fast startup)
   python build.py

   # Portable single-file mode (slower startup)
   python build.py --onefile

   # Clean build artifacts first
   python build.py --clean
   ```

   Output: `dist/ChicagoKeyboard/`

## How to Use

- **Enable/Disable sounds**: Toggle the On/Off capsule button in the Dashboard or use the tray menu.
- **Change a key's sound**: Click any key in the keyboard grid, choose a sound or import a new file, adjust volume, then Save.
- **Reset a key**: In the key's configuration dialog, click "Reset to Default".
- **Import audio**: Click "Import Audio…" in any key's dialog and select a supported audio file.
- **Adjust global volume**: Use the volume slider in the top-right of the Dashboard.
- **Keep running in the background**: Close the window to hide it in the system tray. Double-click the tray icon to reopen it; select **Quit** to exit. Without a system tray, closing the window exits the app.

## Notes

- Default sounds are generated automatically on first run.
- For lowest latency, use uncompressed `.wav` files.
- Settings and imported sounds are stored in `%APPDATA%\ChicagoKeyboard`.
- Reimport compressed audio added by older versions to convert it to WAV, then save the new selection for the affected keys. Importing `click.mp3` creates `click.wav`; replacing an existing WAV requires confirmation.
- The app must remain running to hear typing sounds; it does not install as a system service.
- Windows only (uses `pynput` Win32 backend and Windows-specific APIs for single-instance lock and taskbar icon).

## Regression tests

```bash
pip install pytest
python -m pytest -q
```

