"""
Recorded steps backwards as someone takes them who is driven back from where
he stands: what being shoved a metre and being shoved with no room behind have
in common.

stepping.py puts a clip of steps on the foot he stands on, which suits someone
who sets off of his own accord: his hips come over that foot first. Someone
shoved goes back at once. So here the clip is put where his hips are, heading
the way he faces, and his hips go where the clip's hips go from its first
frame. Each of his feet stays where it stood for as long as the clip's foot
stands, and joins it once that foot steps: no foot is slid along the floor to
where a recorded man happened to have his.

The steps can be made to bring his hips over a given spot as the last of them
lands. They are lengthened or shortened and bent aside, every point by as much
as it is along the way the clip goes (as motion/stride.py lengthens steps), and
the legs are bent again to reach the feet.
"""

import numpy as np
from mathutils import Quaternion, Vector

from in_blender.acting.on_guard import ball_of, feet_of, partway
from in_blender.acting.planted_feet import Footing, stood_on
from in_blender.acting.stepping import ARRIVES_AT, heading_of, level
from in_blender.motion import biped
from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose, eased, mix
from in_blender.motion.skeleton import Skeleton

# Metres the ball of a clip's foot goes from where it stood before it counts as stepping, and the
# metres more over which his own foot joins it. A recorded foot that stands still wanders a centimetre.
STANDS_WITHIN, JOINS_OVER = 0.03, 0.08
# How much of the clip's rising above the height he stood at he rises himself: a man who retreats
# comes up on his toes between steps, one who is driven back stays down.
RISES = 0.3


class GivingGround:
    def __init__(self, skeleton: Skeleton, clip: Clip, stood: Pose, faces: Vector, arrives: Vector | None = None):
        """The clip as he takes it from the pose `stood`, heading the level way `faces`. With
        `arrives`, a spot of the floor, his hips are over that spot as the clip's last step lands."""
        self.skeleton, self.clip = skeleton, clip
        self.start, self.stood_high = level(stood.hips_position), stood.hips_position.z
        turn = Quaternion(UP, heading_of(faces))
        self.placement = Placement(turn, self.start - turn @ level(clip.poses[0].hips_position))
        self.goes = level(self.placement.of(clip.poses[clip.marks[ARRIVES_AT]]).hips_position) - self.start
        self.further = arrives - self.start - self.goes if arrives else Vector()
        self.his = feet_of(skeleton, stood)
        self.joined = {leg: joined(skeleton, clip, leg) for leg in biped.LEGS}

    def at(self, frame: float, was_doing: Pose | None = None, gone_over: float = 1.0) -> Pose:
        """His pose so many frames into the clip. While he is still going over into it (gone_over
        below 1), his body is so far between what he was doing and the clip; his feet are not."""
        body = self.loose(frame)
        if was_doing and gone_over < 1.0:
            body = mix(was_doing, body, gone_over)
        return stood_on(self.skeleton, body, self.feet(frame))

    def loose(self, frame: float) -> Pose:
        """The clip's pose where its steps take his hips, before it is put on his feet."""
        pose = self.placement.of(self.clip.pose_at(frame))
        hips = self.moved(pose.hips_position)
        hips.z -= (1.0 - RISES) * max(0.0, hips.z - self.stood_high)
        return Pose(pose.rotations, hips, pose.hips_orientation)

    def feet(self, frame: float) -> dict[biped.Leg, Footing]:
        """Where his feet are: each where it stood, where the clip's steps have it, or on its way there."""
        steps = feet_of(self.skeleton, self.placement.of(self.clip.pose_at(frame)))
        feet = {}
        for leg, foot in steps.items():
            gone = float(np.interp(frame, range(len(self.joined[leg])), self.joined[leg]))
            feet[leg] = partway(self.his[leg], Footing(self.moved(foot.ankle), foot.foot, foot.toes), gone)
        return feet

    def moved(self, point: Vector) -> Vector:
        """A point of the clip as it is placed, where the lengthened and bent steps have it."""
        along = level(point - self.start).dot(self.goes) / self.goes.length_squared
        return point + self.further * along


def joined(skeleton: Skeleton, clip: Clip, leg: biped.Leg) -> list[float]:
    """For every frame of a clip, how far a foot that stood elsewhere has joined that foot of the
    clip: not at all while the clip's foot stands where it stood, wholly once it has stepped."""
    balls = [ball_of(skeleton, leg, feet_of(skeleton, pose)[leg]) for pose in clip.poses]
    furthest, shares = 0.0, []
    for ball in balls:
        furthest = max(furthest, level(ball - balls[0]).length)
        shares.append(eased(min(1.0, max(0.0, (furthest - STANDS_WITHIN) / JOINS_OVER))))
    return shares
