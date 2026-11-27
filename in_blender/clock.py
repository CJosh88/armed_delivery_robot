"""
Seconds of a shot to frames on Blender's timeline. The shot's first moment is frame 1.
"""

import math


class Clock:
    def __init__(self, fps: int):
        self.fps = fps

    def frame_at(self, seconds: float) -> float:
        """The timeline position of a moment; a fraction when it falls between two frames."""
        return 1.0 + seconds * self.fps

    def seconds_at(self, frame: float) -> float:
        return (frame - 1.0) / self.fps

    def frames_in(self, seconds: float) -> int:
        return math.ceil(seconds * self.fps)
