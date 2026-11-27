"""
Small tools for sound held as an array: mono, one sample every 1/RATE seconds,
as floating point numbers.
"""

from typing import Callable

import numpy as np

RATE = 48_000
Gains = Callable[[np.ndarray], np.ndarray]      # for each frequency in hertz, the factor it is scaled by


def amplitude(decibels: float) -> float:
    return 10.0 ** (decibels / 20.0)


def samples_in(seconds: float) -> int:
    return round(seconds * RATE)


def shaped(sound: np.ndarray, gains: Gains) -> np.ndarray:
    """The sound with every frequency made louder or softer. The whole sound is done at once,
    so its end runs round into its beginning: it should begin and end quietly."""
    spectrum = np.fft.rfft(sound)
    hertz = np.fft.rfftfreq(len(sound), 1.0 / RATE)
    return np.fft.irfft(spectrum * gains(hertz), len(sound)).astype(np.float32)


def below(cutoff: float) -> Gains:
    """Lets through what is lower than the cutoff, and 12 decibels less of every octave above it."""
    return lambda hertz: 1.0 / np.sqrt(1.0 + (hertz / cutoff) ** 4)


def above(cutoff: float) -> Gains:
    return lambda hertz: 1.0 / np.sqrt(1.0 + (cutoff / np.maximum(hertz, 1e-3)) ** 4)


def between(low: float, high: float) -> Gains:
    return lambda hertz: above(low)(hertz) * below(high)(hertz)


def faded(sound: np.ndarray, seconds_in: float, seconds_out: float) -> np.ndarray:
    """The sound coming up from nothing and going down to nothing, in a straight line each way."""
    sound = sound.copy()
    rise, fall = min(samples_in(seconds_in), len(sound)), min(samples_in(seconds_out), len(sound))
    sound[:rise] *= np.linspace(0.0, 1.0, rise, dtype=np.float32)
    sound[len(sound) - fall:] *= np.linspace(1.0, 0.0, fall, dtype=np.float32)
    return sound


def rung(sound: np.ndarray, echo: np.ndarray) -> np.ndarray:
    """The sound as a space answers it: every sample of it followed by the whole echo. As long as the sound."""
    size = 1 << (len(sound) + len(echo) - 2).bit_length()       # a power of two, which is quick
    answered = np.fft.irfft(np.fft.rfft(sound, size) * np.fft.rfft(echo, size), size)
    return answered[:len(sound)].astype(np.float32)


def add_at(track: np.ndarray, sound: np.ndarray, seconds: float) -> None:
    """Lays the sound into the track from that moment on. What falls outside the track is left out."""
    start = samples_in(seconds)
    first, last = max(start, 0), min(start + len(sound), len(track))
    if last > first:
        track[first:last] += sound[first - start:last - start]
