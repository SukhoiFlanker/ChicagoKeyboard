"""
Generate default keyboard sound effects using pure Python (wave + struct).
No external audio libraries required for generation.
"""

import wave
import struct
import math
import os


def generate_wave(filename, duration_ms, freq, decay, harmonics=None, sample_rate=44100):
    """
    Generate a mono WAV file with an exponential decay envelope.
    
    :param filename: Output file path.
    :param duration_ms: Sound duration in milliseconds.
    :param freq: Base frequency in Hz.
    :param decay: Decay factor (higher = faster fade).
    :param harmonics: List of (multiplier, amplitude) tuples.
    :param sample_rate: Samples per second.
    """
    if harmonics is None:
        harmonics = [(1.0, 1.0)]

    num_samples = int(sample_rate * (duration_ms / 1000.0))
    amplitude = 32767 * 0.8  # Stay below clipping

    with wave.open(filename, 'w') as wav:
        wav.setnchannels(1)      # Mono
        wav.setsampwidth(2)      # 16-bit
        wav.setframerate(sample_rate)

        for i in range(num_samples):
            t = i / sample_rate
            envelope = math.exp(-decay * t)
            sample_val = 0.0
            for mult, amp in harmonics:
                sample_val += amp * math.sin(2.0 * math.pi * freq * mult * t)
            sample_val *= envelope
            sample_val = max(-1.0, min(1.0, sample_val))
            wav.writeframes(struct.pack('<h', int(sample_val * amplitude)))


def generate_click(filename, sample_rate=44100):
    """Short, crisp mechanical click."""
    generate_wave(
        filename,
        duration_ms=60,
        freq=800,
        decay=60.0,
        harmonics=[(1.0, 1.0), (2.5, 0.4), (4.0, 0.15)],
        sample_rate=sample_rate
    )


def generate_space_thock(filename, sample_rate=44100):
    """Deeper, slightly longer thock for spacebar."""
    generate_wave(
        filename,
        duration_ms=120,
        freq=280,
        decay=25.0,
        harmonics=[(1.0, 1.0), (1.5, 0.6), (2.2, 0.3)],
        sample_rate=sample_rate
    )


def generate_enter_thud(filename, sample_rate=44100):
    """Low thud for Enter key."""
    generate_wave(
        filename,
        duration_ms=150,
        freq=180,
        decay=18.0,
        harmonics=[(1.0, 1.0), (1.8, 0.5), (2.5, 0.2)],
        sample_rate=sample_rate
    )


def generate_backspace_tick(filename, sample_rate=44100):
    """Sharp, higher tick for backspace."""
    generate_wave(
        filename,
        duration_ms=50,
        freq=1200,
        decay=80.0,
        harmonics=[(1.0, 1.0), (2.0, 0.3)],
        sample_rate=sample_rate
    )


def ensure_default_sounds(sounds_dir):
    """Generate all default sounds if they don't exist."""
    os.makedirs(sounds_dir, exist_ok=True)

    defaults = {
        'default_click.wav': generate_click,
        'space_thock.wav': generate_space_thock,
        'enter_thud.wav': generate_enter_thud,
        'backspace_tick.wav': generate_backspace_tick,
    }

    for filename, generator in defaults.items():
        filepath = os.path.join(sounds_dir, filename)
        if not os.path.exists(filepath):
            generator(filepath)

    return {name: os.path.join(sounds_dir, name) for name in defaults.keys()}
