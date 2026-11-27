"""
One character's movement built up piece after piece: a pose for every frame of
a shot, in the space of the scene's floor.

    sequence = Sequence(library.skeleton, Placement.at((6.5, -8.5), heading_degrees=180))
    sequence.play(library["strike_1"])                      # from its first frame to its last
    sequence.play(library["strike_3"], fade=4)              # takes over during 4 frames
    began = sequence.play(library["shoved_back"], fade=6)
    keying.key(armature, library.skeleton, sequence.poses, first_frame=1)

A piece begins where the movement so far has ended: over the same spot of the
floor, heading the same way (follow_on). Clips cut from one recording with one
footing (clip list: stands_as) instead stay exactly where they stood in it, so
that going from one to the next does not move the feet at all. With a fade,
the movement before carries on underneath for that many frames (crossfade.py).
"""

import math
from typing import Callable

from mathutils import Quaternion, Vector

from in_blender.motion.crossfade import cross_fade
from in_blender.motion.library import Clip
from in_blender.motion.pose import HERE, UP, Placement, Pose
from in_blender.motion.skeleton import Skeleton


def follow_on(skeleton: Skeleton, before: Pose, start: Pose) -> Placement:
    """Where to put a clip whose first pose is `start`, so that it begins where the pose `before`
    is: its hips over the same spot of the floor, heading the same way."""
    turn = Quaternion(UP, skeleton.heading(before) - skeleton.heading(start))
    move = before.hips_position - turn @ start.hips_position
    return Placement(turn, Vector((move.x, move.y, 0.0)))


class Sequence:
    def __init__(self, skeleton: Skeleton, start: Placement = HERE):
        self.skeleton = skeleton
        self.poses: list[Pose] = []
        self.placement = start          # where the piece now playing has its own origin
        self.footing = ""               # the footing of that piece, if it is a clip
        self.carry_on: Callable[[int], Pose] | None = None      # the pose it would have so many frames past its end

    def play(self, clip: Clip, first: float = 0.0, last: float | None = None, fade: int = 0, speed: float = 1.0,
             placement: Placement | None = None) -> int:
        """Adds frames first to last of a clip (all of it by default), played at `speed` times its own
        pace; backwards if last comes before first. Returns the place in self.poses that the clip's
        frame `first` has, from which the places of its marks follow: place + (mark - first) / speed.

        A placement says where the clip's own origin and +X are to be, instead of following on: for
        a clip that has to head a certain way whatever stance it begins in, such as a swing, whose
        +X is where the bat hits."""
        last = clip.last if last is None else last
        shares_footing = clip.footing and clip.footing == self.footing
        if placement is not None:
            self.placement = placement
        elif self.poses and not shares_footing:
            self.placement = follow_on(self.skeleton, self.poses[-1], clip.pose_at(first))
        placement = self.placement
        onward = speed if last >= first else -speed         # a last frame before the first plays the clip backwards
        at = lambda step: placement.of(clip.pose_at(first + step * onward))
        steps = round(abs(last - first) / speed)
        began = len(self.poses) - 1 if self.poses else 0
        self.add([at(step) for step in range(1 if self.poses else 0, steps + 1)], fade)
        self.footing, self.carry_on = clip.footing, lambda step: at(steps + step)
        return began

    def add(self, poses: list[Pose], fade: int = 0) -> None:
        """Adds poses that are already placed on the scene's floor, for example a walk along a path
        (path_walk.py). They follow the last pose there is; nothing is moved to make them meet."""
        fade = min(fade, len(poses)) if self.poses else 0
        if fade:
            poses = cross_fade(self.skeleton, [self.carry_on(step) for step in range(1, fade + 1)], poses[:fade]) + poses[fade:]
        self.poses += poses
        self.footing = ""
        self.carry_on = lambda step: poses[-1]

    def where(self) -> tuple[tuple[float, float], float]:
        """The spot of the floor the hips are over now, and the way they face in degrees (0 along +X)."""
        hips = self.poses[-1].hips_position
        return (hips.x, hips.y), math.degrees(self.skeleton.heading(self.poses[-1]))

    def hold(self, frames: int) -> None:
        """Stays in the last pose for so many frames. Breathing is laid over a held stretch afterwards (breathing.py)."""
        held = self.poses[-1]
        self.poses += [held] * frames
        self.carry_on = lambda step: held
