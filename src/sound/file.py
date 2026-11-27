"""
The sound track as a file, and in the files of a replay.

The .mp4 files get AAC, which is what body cameras record. replay.webm gets
Vorbis: VS Code plays .webm, and its player has no AAC.
"""

import subprocess
import wave
from pathlib import Path

import numpy as np

from sound.signals import RATE

CODECS = {".mp4": ["-c:a", "aac", "-b:a", "96k"], ".webm": ["-c:a", "libvorbis", "-q:a", "4"]}


def write_wav(sound: np.ndarray, path: Path) -> None:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes((np.clip(sound, -1.0, 1.0) * 32767.0).astype("<i2").tobytes())


def put_into(video: Path, track: Path) -> None:
    """Gives a video the sound track, in place of any it had. Its pictures are copied as they are."""
    with_sound = video.with_name(f"with_sound_{video.name}")
    command = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(track), "-map", "0:v", "-map", "1:a",
               "-c:v", "copy", *CODECS[video.suffix], "-shortest", *(["-movflags", "+faststart"] if video.suffix == ".mp4" else []),
               str(with_sound)]
    subprocess.run(command, check=True)
    with_sound.replace(video)
