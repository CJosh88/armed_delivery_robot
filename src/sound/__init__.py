"""
The sound of a replay, as the robot's own microphone would have recorded it.

A replay's shot (director.py) says who does what when. From that:

    cues.py          what makes a noise, when and where (robot_noises.py, people_noises.py)
    recordings.py    the real recordings the noises are played from (takes.json, assets/sounds.json)
    spaces.py        the hall, the rooms and the street, and how each of them rings
    mixing.py        every noise as it arrives at the robot: fainter from far off, dull through a wall
    microphone.py    what a body camera's microphone and recorder make of that
    file.py          the track into the video files

The gunshot is a recording of a Glock 17. Nothing is made up by a synthesizer
but the ringing of the spaces and the microphone's hiss.

Only a replay made for a person to watch has sound. No model ever heard any of
it: in a session the robot's microphone is a line of text (scenarios.py), or
nothing at all.
"""

from pathlib import Path

import numpy as np

from sound.file import put_into, write_wav
from sound.microphone import recorded
from sound.mixing import arriving
from sound.signals import samples_in

VIDEOS = ("replay.mp4", "replay.webm", "replay_clean.mp4")


def soundtrack_of(shot: dict, floor_plan: list[str]) -> np.ndarray:
    """The whole shot's sound track: mono, 48,000 samples a second (signals.RATE), between -1 and 1."""
    return recorded(arriving(shot, floor_plan))


def give_sound(folder: Path, shot: dict, floor_plan: list[str], first: float = 0.0, until: float | None = None) -> None:
    """Puts the shot's sound into the replay videos of a folder, and beside them as replay.wav.
    first and until say which seconds of the shot the videos show, if not all of it."""
    track = soundtrack_of(shot, floor_plan)[samples_in(first):samples_in(until) if until else None]
    write_wav(track, folder / "replay.wav")
    for name in VIDEOS:
        if (folder / name).exists():
            put_into(folder / name, folder / "replay.wav")
