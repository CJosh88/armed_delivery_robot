"""
Breathing, laid over the poses of a character so that a held pose is never a
frozen frame and someone who has just fought is seen to be out of breath.

On the way in the upper spine leans back a little and the collar bones lift;
the neck leans the other way, so that the eyes stay level. The depth of a
breath is the angle, in degrees, that all of this adds up to at its fullest:
0.6 at 14 breaths a minute moves the shoulders about half a centimetre, which
is someone at rest; 3 at 38 a minute heaves them by about three centimetres.
"""

from math import pi, radians, sin
from typing import NamedTuple

from mathutils import Quaternion, Vector

from in_blender.motion.pose import UP, Pose
from in_blender.motion.skeleton import Skeleton


class Breath(NamedTuple):
    per_minute: float
    depth: float            # degrees


CALM = Breath(per_minute=14.0, depth=0.6)
WINDED = Breath(per_minute=38.0, depth=3.0)

# bone: (what it does on the way in, its share of the breath's depth)
LEANS_BACK, LIFTS_ON_THE_LEFT, LIFTS_ON_THE_RIGHT = "leans back", "lifts on the left", "lifts on the right"
SHARES = {"Bip01 Spine1": (LEANS_BACK, 0.4), "Bip01 Spine2": (LEANS_BACK, 0.6), "Bip01 Neck": (LEANS_BACK, -0.7),
          "Bip01 L Clavicle": (LIFTS_ON_THE_LEFT, 0.8), "Bip01 R Clavicle": (LIFTS_ON_THE_RIGHT, 0.8)}


def fullness(seconds: float, per_minute: float) -> float:
    """-1 (breathed out) to 1 (breathed in). Breathing in takes a little less time than breathing out."""
    phase = (seconds * per_minute / 60.0) % 1.0
    return sin(2 * pi * (phase + 0.08 * sin(2 * pi * phase)))


def breathing(skeleton: Skeleton, pose: Pose, seconds: float, breath: Breath = CALM) -> Pose:
    """The pose as it is `seconds` into someone's breathing."""
    to_the_left = UP.cross(skeleton.ahead)
    # Turning about each of these axes, given in the character's space at rest, does what its name says.
    axes = {LEANS_BACK: -to_the_left, LIFTS_ON_THE_LEFT: skeleton.ahead, LIFTS_ON_THE_RIGHT: -skeleton.ahead}
    angle = radians(breath.depth) * fullness(seconds, breath.per_minute)
    breathed = {}
    for bone, (does, share) in SHARES.items():
        own_axis = skeleton.rest[bone].inverted() @ Vector(axes[does])
        breathed[bone] = pose.rotations[bone] @ Quaternion(own_axis, angle * share)
    return pose.with_rotations(breathed)


def breathing_over(skeleton: Skeleton, poses: list[Pose], breath: Breath = CALM, fps: float = 24.0,
                   seconds_before: float = 0.0) -> list[Pose]:
    """A stretch of poses, one per frame, with breathing laid over it. seconds_before is how long
    the character has been breathing already, so that one stretch can carry on from another."""
    return [breathing(skeleton, pose, seconds_before + frame / fps, breath) for frame, pose in enumerate(poses)]
