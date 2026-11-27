"""
How the attacker stands whenever he stands with the bat: the library's
bat_ready, a man threatening someone who sits on the floor in front of him.
Wide and staggered, the left foot ahead, knees bent, leaning in, the bat cocked
over the right shoulder in both hands.

He is never still in it. In the recording's first half second its man sinks
onto his front leg and leans in, his feet where they are (after that he steps
and turns). That stretch is played to and fro, slowly, so that he rocks in and
out for as long as he stands.

The poses are in the clip's own space: its origin is the spot under his hips
as the recording begins, and the one he threatens is straight ahead, along +X.
"""

from math import cos, pi

from in_blender.motion.library import Library
from in_blender.motion.pose import Pose

CLIP = "bat_ready"
ROCKS_BETWEEN = (2.0, 12.0)     # frames of the clip he rocks to and fro between
# Going to and fro he is fastest in the middle: this multiple of the recorded speed there.
ROCKS_AT_PACE = 0.8
FRAMES_A_SECOND = 24.0          # of the library's clips


class Stance:
    def __init__(self, library: Library):
        self.clip = library[CLIP]
        first, last = ROCKS_BETWEEN
        # Seconds from one end of the stretch to the other and back.
        self.rocks_every = pi * (last - first) / (FRAMES_A_SECOND * ROCKS_AT_PACE)

    def frame_at(self, seconds: float) -> float:
        """The frame of the clip he is at after standing for so long: to one end of the stretch and
        back, coming to rest and setting off again gently at each."""
        first, last = ROCKS_BETWEEN
        return first + (last - first) * (0.5 - 0.5 * cos(2.0 * pi * seconds / self.rocks_every))

    def pose_at(self, seconds: float) -> Pose:
        """The stance after standing for so long, in the clip's own space."""
        return self.clip.pose_at(self.frame_at(seconds))
