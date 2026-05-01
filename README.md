# ChicagoKeyboard

A desktop typing sound feedback application for Windows (and cross-platform).

## Features

- **Automatic key sounds**: Plays a unique sound on every keypress via a global keyboard hook.
- **Per-key customization**: Dashboard lets you assign different audio files and volumes to individual keys.
- **Import external audio**: Bring in your own `.wav`, `.mp3`, `.ogg`, or `.flac` files.
- **System tray**: Runs quietly in the background; open the Dashboard anytime from the tray icon.
- **Global volume control**: Adjust overall loudness without changing per-key settings.
- **Clean, minimal UI**: Light theme with a realistic keyboard layout.

## Project Structure

```
ChicagoKeyboard/
├── main.py                  # Application entry point
├── requirements.txt         # Python dependencies
├── config.json              # User settings (auto-generated)
├── core/                    # Backend modules
│   ├── config.py            # Configuration management
│   ├── audio_engine.py      # Low-latency audio playback (Qt Multimedia)
│   ├── key_listener.py      # Global keyboard listener (pynput)
│   └── sound_generator.py   # Generates default WAV sounds
├── ui/                      # Frontend modules
│   ├── main_window.py       # Main window wrapper
│   ├── dashboard.py         # Key mapping grid and settings UI
│   └── tray_icon.py         # System tray icon and menu
├── resources/
│   └── sounds/              # Default and imported audio files
└── build.py                 # PyInstaller build script
```

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   python main.py
   ```

### Build executable

Use the included `build.py` script to create a Windows executable:

```bash
# Default: onedir mode (recommended, fast startup)
python build.py

# Single-file mode (portable, slower startup)
python build.py --onefile

# Clean old artifacts before building
python build.py --clean
```

The output will be in `dist/ChicagoKeyboard/`.

## How to Use

- **Enable/Disable sounds**: Toggle the switch in the Dashboard or use the tray menu.
- **Change a key's sound**: Click any key in the Dashboard grid, choose an existing sound or import a new file, adjust volume, then Save.
- **Reset a key**: In the key's configuration dialog, click "Reset to Default".
- **Import audio**: In any key's dialog, click "Import Audio…" and select a supported audio file. It will be copied into the user data folder.

## Notes

- Default sounds are generated automatically on first run.
- For lowest latency, use uncompressed `.wav` files.
- The app must remain running to hear typing sounds; it does not install as a system service.
