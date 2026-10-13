"""Decode imported audio to a validated PCM WAV before replacing any file."""

import os
from pathlib import Path
import tempfile

import soundfile as sf


def import_audio(source, destination):
    """Convert to 16-bit mono/stereo WAV, preserving destination on failure."""
    destination = Path(destination)
    temporary = None
    try:
        with sf.SoundFile(source) as audio:
            if audio.channels not in (1, 2):
                raise ValueError("Please choose a mono or stereo audio file.")
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                dir=destination.parent, suffix=".tmp", delete=False
            ) as handle:
                temporary = Path(handle.name)
            frames = 0
            with sf.SoundFile(
                temporary, mode="w", samplerate=audio.samplerate,
                channels=audio.channels, format="WAV", subtype="PCM_16"
            ) as output:
                for block in audio.blocks(blocksize=65536, dtype="float32", always_2d=True):
                    output.write(block)
                    frames += len(block)
            if not frames:
                raise ValueError("The selected file contains no audio.")
        # Close both handles before replacing (also supports reimporting a WAV
        # already in the sounds folder on Windows).
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
