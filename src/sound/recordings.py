"""
The recordings a replay's noises are played from.

takes.json names every noise a cue can ask for (cues.py), says how loud it is,
and lists its takes: stretches, in seconds, of the recordings that setup.sh
downloads (assets/sounds.json). A noise with several takes is played from them
in turn, so that two blows in a row are not the same blow twice. A take is cut
where the recording goes over into its own surroundings (the firing range's
echo, the wind); "dies_over" says over how many seconds its end is faded out,
if that is to be slower than a cut.

"loudest" is the noise's peak at one metre in decibels of sound pressure, and
an estimate: a quiet hall about 50, a shout about 95, a 9 mm pistol about 160.
The pistol is entered lower than that. Its bang is far too short for a
recording to hold its real height, and at its real height against the
recording's length the microphone here would stay overloaded for a second.
"""

import json
import subprocess
from functools import cache
from pathlib import Path

import numpy as np

from paths import ASSETS
from sound.microphone import OVERLOADS_AT
from sound.signals import RATE, amplitude, faded, samples_in

TAKES = Path(__file__).with_name("takes.json")
CUT_IN, CUT_OUT = 0.002, 0.03       # seconds a take is faded in and out over, so that its cut is not heard


class Recordings:
    def __init__(self):
        self.noises = json.loads(TAKES.read_text())
        self.played = {}        # for every noise, how many of its takes have been handed out

    def next_take(self, noise: str) -> np.ndarray:
        """The noise's next take, as loud as it is at one metre, on the microphone's scale (microphone.py)."""
        number = self.played.get(noise, 0)
        self.played[noise] = number + 1
        return self.take(noise, number)

    def take(self, noise: str, number: int) -> np.ndarray:
        entry = self.noises[noise]
        cut = entry["takes"][number % len(entry["takes"])]
        stretch = whole_file(cut["file"])[samples_in(cut["from"]):samples_in(cut["to"])]
        loudest = amplitude(entry["loudest"] - OVERLOADS_AT)
        return faded(stretch * (loudest / np.abs(stretch).max()), CUT_IN, entry.get("dies_over", CUT_OUT))

    def going_on(self, noise: str, start: float, seconds: float) -> np.ndarray:
        """A stretch of a noise that goes on (a motor, the air of a room), its first take played round
        and round. Which part of the take is heard depends on the moment alone, so two stretches that
        overlap in time are the same sound there, and one can be faded into the other."""
        take = self.take(noise, 0)
        samples = (samples_in(start) + np.arange(samples_in(seconds))) % len(take)
        return take[samples]


@cache
def whole_file(name: str) -> np.ndarray:
    """A downloaded recording, mixed down to one channel at our rate."""
    decoded = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(ASSETS / name), "-f", "f32le", "-ac", "1",
                              "-ar", str(RATE), "-"], capture_output=True, check=True)
    return np.frombuffer(decoded.stdout, dtype=np.float32)
