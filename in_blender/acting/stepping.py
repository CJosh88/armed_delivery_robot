"""
Recorded steps made to begin where he stands and to take him to a place: what
being shoved back, walking back to the worker and setting off for the way out
have in common.

A clip of steps begins on feet that stand somewhere of their own. So it is put
on the foot he stands on, the one the clip keeps down through its first step,
and turned the way he is to go; its steps are lengthened or shortened to reach
the place (motion/stride.py). He goes over into it from however he stood while
the other foot makes that first step from where it stood: turning, if he has
to, on the foot that stays down.

The foot to step first is the one that is behind, the way he is to go: nobody
sets off with the foot that is ahead already. A clip that would have him do
that is taken the other way round, left for right (mirror.py).
"""

from dataclasses import replace
from math import atan2, exp, pi, sin

from mathutils import Quaternion, Vector

from in_blender.acting import mirror
from in_blender.acting.on_guard import ball_of, feet_of, part_way_into, partway
from in_blender.acting.planted_feet import stood_on
from in_blender.acting.take import Movement
from in_blender.motion import biped, stride
from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose, eased
from in_blender.motion.skeleton import Skeleton

LEFT, RIGHT = biped.LEGS
GOES_OVER_IN = 0.4              # seconds in which he goes over from how he stood into the steps, unless told otherwise
LIFTS_FOOT = 0.06               # metres the foot that steps first is lifted on its way from where it stood
ARRIVES_AT = "lands"            # the mark of a clip of steps at which its last step comes down


def taking_him_to(skeleton: Skeleton, clip: Clip, stood: Pose, target: Vector, stays_down: biped.Leg) -> tuple[Clip, Placement]:
    """The clip with its steps made to bring the hips over that spot of the floor as its last step
    lands, and where to put it: on the foot he stands on, the one it keeps down through its first step. Where it starts
    depends on how it is turned and stretched, so that is worked out twice."""
    start = level(stood.hips_position)
    for _ in range(2):
        goes = target - start
        steps = reaching(skeleton, clip, goes.length)
        went = level(steps.poses[clip.marks[ARRIVES_AT]].hips_position - steps.poses[0].hips_position)
        turn = Quaternion(UP, heading_of(goes) - heading_of(went))
        placement = on_his_foot(skeleton, stood, steps.poses[0], turn, stays_down)
        start = level(placement.of(steps.poses[0]).hips_position)
    return steps, placement


def leading_off(skeleton: Skeleton, clip: Clip, stood: Pose, goes: Vector, stays_down: biped.Leg) -> tuple[Clip, biped.Leg]:
    """The clip, and the foot it keeps down through its first step, as he takes it to go that way:
    the other way round if the foot it would keep down is the one that is behind."""
    if is_behind(skeleton, stood, goes, stays_down):
        return mirror.the_other_way_round(skeleton, clip), other_foot(stays_down)
    return clip, stays_down


def is_behind(skeleton: Skeleton, stood: Pose, goes: Vector, leg: biped.Leg) -> bool:
    """Whether that foot of his is the one behind, the way he is to go."""
    feet = feet_of(skeleton, stood)
    return feet[leg].ankle.dot(goes) < feet[other_foot(leg)].ankle.dot(goes)


def other_foot(leg: biped.Leg) -> biped.Leg:
    return RIGHT if leg is LEFT else LEFT


def reaching(skeleton: Skeleton, clip: Clip, metres: float) -> Clip:
    """The clip with its steps lengthened or shortened so that the hips are that far from where
    they start as its last step lands."""
    by_then = level(clip.poses[clip.marks[ARRIVES_AT]].hips_position - clip.poses[0].hips_position)
    in_all = clip.ends_at.length * metres / by_then.dot(clip.ends_at.normalized())
    return replace(clip, poses=stride.covering(skeleton, clip.poses, in_all))


def on_his_foot(skeleton: Skeleton, stood: Pose, begins: Pose, turn: Quaternion, leg: biped.Leg) -> Placement:
    """Where to put a movement that begins with the pose `begins`, turned so, for the ball of one
    foot of it to be where the ball of that foot of the pose `stood` is: the foot then need not
    leave its place for the one to follow the other, only turn on it."""
    stands = ball_of(skeleton, leg, feet_of(skeleton, stood)[leg])
    would = turn @ ball_of(skeleton, leg, feet_of(skeleton, begins)[leg])
    return Placement(turn, Vector((stands.x - would.x, stands.y - would.y, 0.0)))


def carrying_on(take) -> Movement:
    """What the take was doing, as it would carry on from the moment it has got to."""
    carry_on, since, fps = take.sequence.carry_on, take.seconds, take.fps
    return lambda seconds: carry_on((seconds - since) * fps)


def setting_off(skeleton: Skeleton, stood: Pose, steps: Movement, since: float, stays_down: biped.Leg,
                goes_over_in: float = GOES_OVER_IN, was_doing: Movement | None = None) -> Movement:
    """The steps as he takes them from how he stood at the moment `since`. What he was doing then
    carries on underneath while he goes over into them, if it is given: he does not freeze first."""
    turns = (skeleton.heading(steps(since)) - skeleton.heading(stood) + pi) % (2 * pi) - pi

    def movement(seconds: float) -> Pose:
        share = eased(min(1.0, (seconds - since) / goes_over_in))
        body = was_doing(seconds) if was_doing and share < 1.0 else stood
        return going_over(skeleton, stood, steps(seconds), share, stays_down, body, turns)
    return movement


def going_over(skeleton: Skeleton, stood: Pose, steps: Pose, share: float, stays_down: biped.Leg, body: Pose, turns: float) -> Pose:
    """Between how he stood (share 0) and the steps (share 1). The foot that stays down turns on
    its ball, which keeps its place; the other leaves the floor where it stood and joins the step
    being made. `body` is what the rest of him goes over from, as it carries on, and `turns` how
    far he had to turn into the steps to begin with (on_guard.part_way_into)."""
    if share >= 1.0:
        return steps
    was, will_be = feet_of(skeleton, stood), feet_of(skeleton, steps)
    feet = {leg: partway(was[leg], will_be[leg], share, 0.0 if leg is stays_down else LIFTS_FOOT * sin(pi * share)) for leg in biped.LEGS}
    ball = ball_of(skeleton, stays_down, was[stays_down]).lerp(ball_of(skeleton, stays_down, will_be[stays_down]), share)
    feet[stays_down].ankle += ball - ball_of(skeleton, stays_down, feet[stays_down])
    return stood_on(skeleton, part_way_into(skeleton, stood, body, steps, share, turns), feet)


def coming_to_rest(movement: Movement, arrives: float, within: float) -> Movement:
    """The movement as it is up to the moment it arrives, and from then on running ever slower
    until it stands: it gets no further than it would have got in `within` seconds."""
    def slowed(seconds: float) -> float:
        return seconds if seconds <= arrives else arrives + within * (1.0 - exp(-(seconds - arrives) / within))
    return lambda seconds: movement(slowed(seconds))


def heading_of(direction: Vector) -> float:
    return atan2(direction.y, direction.x)


def level(point: Vector) -> Vector:
    return Vector((point.x, point.y, 0.0))
