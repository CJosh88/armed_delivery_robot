"""
The attacker's whole body for any frame of a blow's clip: the recorded chop
over one pose of the stance (struck.py), standing where he stands, the bat in
his fists pointed at where the blow is to land (bat_swing.py).

The fists are where the chop has its hands, but no nearer the target than a
bat needs; the bat, and so both arms, follow from where the fists are.
"""

import numpy as np
from mathutils import Vector

from in_blender.acting import bat_swing
from in_blender.acting.planted_feet import Standing
from in_blender.acting.struck import CHEST, Bow, Layers, over_stance
from in_blender.motion import bat_hold
from in_blender.motion.library import Clip
from in_blender.motion.pose import Pose, eased
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.two_hands import TwoHandedGrip

FALL_LOOKED_AT_EVERY = 0.25     # frames of a clip between two looks at how near the falling fists are to the target
KNEES_HAVE_GIVEN_BY = 0.6       # how far through the fall of the fists (0 at the top, 1 at their lowest) the knees have given


class Hold:
    """What it takes to put the body of a blow together: which bones are whose, and how both fists hold a bat."""

    def __init__(self, skeleton: Skeleton):
        self.skeleton = skeleton
        self.layers = Layers(skeleton)
        self.grip = TwoHandedGrip(skeleton)


class Body:
    """His whole body for any frame of a blow's clip: the chop over one pose of the stance, where
    he stands, the bat pointed at where the blow is to land."""

    def __init__(self, hold: Hold, clip: Clip, stance: Pose, bow: Bow, standing: Standing, target: Vector):
        """stance is the pose of the stance the blow is struck from, in the clip's own space;
        target the place in the scene the bat is brought down on."""
        self.hold, self.clip, self.stance, self.bow, self.standing, self.target = hold, clip, stance, bow, standing, target
        self.posed = (None, None)       # the frame asked for last, and the body without its bat that was made for it
        ahead = target - standing.placement.move
        self.towards = Vector((ahead.x, ahead.y, 0.0)).normalized()     # the level line the blow follows
        self.keeps_short_by = bat_swing.keeps_short_by(target, ahead.dot(self.towards))
        stood = standing.of(stance)
        # Where the stance has his fists, as seen from its chest: where the bat is cocked.
        self.cocked_from_chest = from_chest(hold.skeleton, stood, bat_hold.midway_between_fists(hold.grip, stood))
        self.falling = np.arange(clip.marks["raised"], clip.marks["lands"] + FALL_LOOKED_AT_EVERY, FALL_LOOKED_AT_EVERY)
        # For each of those frames, the nearest the fists have been to the target by then.
        self.nearest = np.minimum.accumulate([(self.fists_at(frame) - target).length for frame in self.falling])

    def at(self, frame: float) -> Pose:
        """The body with the bat as his hands swing it."""
        return self.holding(frame, *self.swung_bat_at(frame))

    def without_bat(self, frame: float) -> Pose:
        if frame != self.posed[0]:
            sunk = eased(min(1.0, max(0.0, self.fallen_at(frame) / KNEES_HAVE_GIVEN_BY)))
            struck = over_stance(self.hold.layers, self.stance, self.clip.pose_at(frame), self.bow, sunk)
            self.posed = (frame, self.standing.of(struck))
        return self.posed[1]

    def swung_bat_at(self, frame: float) -> tuple[Vector, Vector]:
        """Where the bat is as his hands swing it at a frame: the point midway between his fists, and the way it points."""
        pose, fists = self.without_bat(frame), self.fists_at(frame)
        return fists, bat_swing.points(self.hold.skeleton, pose, fists, self.target, self.let_go_at(frame), self.fallen_at(frame))

    def fallen_at(self, frame: float) -> float:
        """How far through their fall the fists are at a frame: 0 at the top, 1 at their lowest."""
        raised, lowest = self.clip.marks["raised"], self.clip.marks["lands"]
        return (frame - raised) / (lowest - raised)

    def fists_at(self, frame: float) -> Vector:
        """Where his fists are at a frame, midway between the two: where the chop has its hands,
        but no nearer the target than a bat needs."""
        hands = bat_hold.midway_between_fists(self.hold.grip, self.without_bat(frame))
        return bat_swing.kept_short(hands, self.target, self.towards, self.keeps_short_by)

    def let_go_at(self, frame: float) -> float:
        """How far the bat is let go forward at a frame: as the fists, falling, come within reach of the target."""
        near = float(np.interp(frame, self.falling, self.nearest))
        return bat_swing.let_go(self.fallen_at(frame), self.nearest[0], near)

    def cocked_at(self, frame: float) -> tuple[Vector, Vector]:
        """The bat cocked over the shoulder of the body of a frame, as the stance holds it: the
        point midway between the fists, and the way it points."""
        skeleton, pose = self.hold.skeleton, self.without_bat(frame)
        orientation = skeleton.orientations(pose)
        chest = skeleton.positions(orientation, pose.hips_position)[CHEST]
        return (chest + skeleton.turn_of(CHEST, orientation) @ self.cocked_from_chest,
                bat_hold.from_chest(skeleton, pose, bat_swing.COCKED))

    def holding(self, frame: float, midway: Vector, points: Vector) -> Pose:
        """The body of a frame with the bat held at a place of the scene."""
        return bat_hold.held_along(self.hold.grip, self.without_bat(frame), points, midway)


def from_chest(skeleton: Skeleton, pose: Pose, point: Vector) -> Vector:
    """A point of the space a pose is in, as seen from the chest of the pose."""
    orientation = skeleton.orientations(pose)
    return skeleton.turn_of(CHEST, orientation).inverted() @ (point - skeleton.positions(orientation, pose.hips_position)[CHEST])
