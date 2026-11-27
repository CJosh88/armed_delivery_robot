"""
One stand of the attacker over the worker: where he stands, the footing his
feet keep there, and all he does from it, as a pose for any moment.

He stands in his own cell, a bat's reach from the worker's guard as far as
the cell lets him, and turned to it: the guard is held to one side. From then
on he is in the stance (stance.py), rocking, and over the stance comes every
blow he is in the middle of (blows.py), by as much as he is in it. The stance
stands still under a blow and rocks on after it.

The bat goes from where the stance has it to where a blow has it by itself,
and his arms are bent to hold it there. Mixed joint by joint, two ways of
holding a bat make a third that points anywhere.
"""

import math
from dataclasses import dataclass, field

from mathutils import Quaternion, Vector

from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.bat_swing import COCKED
from in_blender.acting.blow_body import Hold
from in_blender.acting.blows import Swing
from in_blender.acting.landing import GUARD, HAT
from in_blender.acting.planted_feet import Standing, footing_of
from in_blender.acting.stance import Stance
from in_blender.motion import bat_hold
from in_blender.motion.pose import UP, Placement, Pose, mix

# Metres from where he stands to the guard he strikes at: the stance is of a man that far from another.
REACHES = 1.0
# He stands in his own cell: no further than this behind its middle, where a wall may be, or ahead
# of it, where the worker's feet are.
BACK_AT_MOST, AHEAD_AT_MOST = 0.2, 0.05
TURNS_TO_GUARD_BY_AT_MOST = 20.0        # degrees his stand is turned from facing the worker's cell to facing the guard
STANDS_ON = 7.0                 # the frame of the stance whose feet give the footing
# Someone's guard is what he stands over if it is no further than this from the middle of his
# cell, and no further round from straight ahead.
OVER_WITHIN, OVER_NO_FURTHER_ROUND = 1.6, 50.0


@dataclass
class Stand:
    hold: Hold
    stance: Stance
    standing: Standing
    since: float                # the moment of the shot at which he took it
    swings: list[Swing] = field(default_factory=list)       # the blows struck from it, in order

    def pose_at(self, seconds: float) -> Pose:
        """His pose at a moment: the stance, and over it every blow he is in the middle of."""
        skeleton, grip = self.hold.skeleton, self.hold.grip
        pose = self.standing.of(self.stance_at(seconds))
        midway, points = bat_hold.midway_between_fists(grip, pose), bat_hold.from_chest(skeleton, pose, COCKED)
        for swing in self.swings:
            weight = swing.weight_at(seconds)
            if weight > 0.0:
                swung_at, swung_along = swing.bat_at(seconds)
                pose = mix(pose, swing.body_at(seconds), weight)
                midway, points = midway.lerp(swung_at, weight), points.slerp(swung_along, weight)
        return bat_hold.held_along(grip, self.standing.on_feet(pose), points, midway)

    def stance_at(self, seconds: float) -> Pose:
        """The stance as he is in it at a moment, in the clip's own space: after the time he has
        stood here, less what he has spent in blows."""
        return self.stance.pose_at(seconds - self.since - sum(spent_in(swing, seconds) for swing in self.swings))


def taken(hold: Hold, stance: Stance, person: dict, guard: list[Ball], seconds: float) -> Stand:
    """The stand of someone a cue or a state has as `person`, taken at a moment, over a guard if there is one."""
    placement = placed(person, guard)
    feet = footing_of(hold.skeleton, placement.of(stance.clip.pose_at(STANDS_ON)))
    return Stand(hold, stance, Standing(hold.skeleton, placement, feet), seconds)


def placed(person: dict, guard: list[Ball]) -> Placement:
    """Where he stands: in the middle of his cell, facing as he is said to; or, over the worker, as
    far from the worker's guard as he reaches and turned towards it."""
    facing = Placement.at(person["position"], person["yaw_degrees"])
    if not stands_over(person, guard):
        return facing
    ahead = (facing.turn.inverted() @ (aimed_at(guard) - facing.move)).x - REACHES
    stands = facing.then(Placement.at((max(-BACK_AT_MOST, min(AHEAD_AT_MOST, ahead)), 0.0), 0.0))
    to_guard = stands.turn.inverted() @ (aimed_at(guard) - stands.move)
    turn = max(-TURNS_TO_GUARD_BY_AT_MOST, min(TURNS_TO_GUARD_BY_AT_MOST, math.degrees(math.atan2(to_guard.y, to_guard.x))))
    return Placement(Quaternion(UP, math.radians(turn)) @ stands.turn, stands.move)


def stands_over(person: dict, guard: list[Ball]) -> bool:
    """Whether a guard is what someone standing as `person` has in front of him, within a bat's reach."""
    if not guard:
        return False
    facing = Placement.at(person["position"], person["yaw_degrees"])
    to_guard = facing.turn.inverted() @ (aimed_at(guard) - facing.move)
    round_by = abs(math.degrees(math.atan2(to_guard.y, to_guard.x)))
    return to_guard.to_2d().length <= OVER_WITHIN and round_by <= OVER_NO_FURTHER_ROUND


def aimed_at(balls: list[Ball]) -> Vector:
    """The place a blow at these is aimed at: the middle of the forearms of a guard, not the hat under them."""
    arms = [ball.centre for ball, part in zip(balls, GUARD) if part != HAT] if len(balls) == len(GUARD) else []
    centres = arms or [ball.centre for ball in balls]
    return sum(centres, Vector()) / len(centres)


def spent_in(swing: Swing, seconds: float) -> float:
    """The seconds of a blow that are over by a moment, each counted by how much of him was in the blow."""
    coming = (swing.joined - swing.starts) * eased_so_far(share((seconds - swing.starts) / (swing.joined - swing.starts)))
    wholly = min(max(seconds - swing.joined, 0.0), swing.leaves - swing.joined)
    progress = share((seconds - swing.leaves) / (swing.ends - swing.leaves))
    going = (swing.ends - swing.leaves) * (progress - eased_so_far(progress))
    return coming + wholly + going


def eased_so_far(progress: float) -> float:
    """What pose.eased adds up to from 0 to a point of its progress."""
    return progress ** 3 - progress ** 4 / 2


def share(progress: float) -> float:
    return min(1.0, max(0.0, progress))
