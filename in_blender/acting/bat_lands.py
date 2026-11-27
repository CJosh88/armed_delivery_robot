"""
Where and when the bat of a blow lands: the frame of its clip in which the bat
first touches what is in its way, the frame in which it comes down on a guard
that has given way under it, and the blow as the worker takes it (landing.py).

The bat is wherever the attacker's pose has it, and that depends on how he
stands and holds it (blows.py). So each function here is given `pose_at`: his
pose, standing as he does for the blow, for any frame of the blow's clip.
"""

from dataclasses import dataclass, replace
from typing import Callable

from in_blender.acting.bat_in_hand import Ball, nearest, point_on_bat, touches
from in_blender.acting.landing import GUARD, Landing
from in_blender.motion.library import Clip
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

BARREL_FROM = 0.25              # metres beyond the fist from which the bat counts as hitting the worker
LOOKED_AT_EVERY = 0.1           # frames of a clip between two looks at where the bat is
FOLLOWS_THROUGH = 2.0           # frames of a blow's clip: the furthest the bat goes on down with a guard that gives way
HALVINGS = 6                    # of the stretch between two looks, to find the moment the bat touches to the millimetre
FELT_OVER = 0.5                 # frames of the clip before the bat touches, over which its speed there is measured

PoseAt = Callable[[float], Pose]


@dataclass
class Blow:
    clip: Clip
    lands: float                # the moment of the shot at which it lands
    touches: float              # the frame of the clip at which the bat reaches the target


def as_recorded(clip: Clip, lands: float) -> Blow:
    """A blow that nothing stops: it lands when the clip is at its lowest."""
    return Blow(clip, lands, clip.marks["lands"])


def stopped(blow: Blow, skeleton: Skeleton, pose_at: PoseAt, target: list[Ball], from_metres: float) -> Blow:
    """A blow stopped by a target: found by trying the clip's frames, from the bat raised to its
    lowest, for when the bat, from so many metres beyond the fist, reaches the target."""
    on_target = lambda frame: touches(skeleton, pose_at(frame), target, from_metres)
    raised, lowest = blow.clip.marks["raised"], blow.clip.marks["lands"]
    first = next((frame for frame in every(raised, lowest) if on_target(frame)), None)
    if first is None:           # nothing in the way: the blow as it was recorded
        return blow
    return replace(blow, touches=first_touch(on_target, first - LOOKED_AT_EVERY, first) if first > raised else first)


def every(first: float, last: float) -> list[float]:
    """The frames at which the bat is looked at, from one frame of a clip to another."""
    return [first + step * LOOKED_AT_EVERY for step in range(round((last - first) / LOOKED_AT_EVERY) + 1)]


def comes_down_on(blow: Blow, skeleton: Skeleton, pose_at: PoseAt, guard: list[Ball]) -> float:
    """The frame of a blow's clip, from the one in which it first touched, in which the bat comes
    down on a guard that has given way since; FOLLOWS_THROUGH further at the most."""
    on_guard = lambda frame: touches(skeleton, pose_at(frame), guard, BARREL_FROM)
    frames = every(blow.touches, blow.touches + FOLLOWS_THROUGH)
    first = next((frame for frame in frames if on_guard(frame)), None)
    if first is None:
        return frames[-1]
    return first if first == blow.touches else first_touch(on_guard, first - LOOKED_AT_EVERY, first)


def first_touch(touching: Callable[[float], bool], clear: float, touched: float) -> float:
    """The frame at which the bat first touches, between one in which it is clear and a later one
    in which it touches: found by halving the stretch between them."""
    for _ in range(HALVINGS):
        middle = (clear + touched) / 2
        clear, touched = (clear, middle) if touching(middle) else (middle, touched)
    return touched


def as_taken(blow: Blow, skeleton: Skeleton, pose_at: PoseAt, guard: list[Ball], frames_a_second: float) -> Landing:
    """The blow as the worker takes it: what of his guard the bat touched, and how it was going
    there. frames_a_second is the pace the clip is swung at as it lands."""
    touching, just_before = pose_at(blow.touches), pose_at(blow.touches - FELT_OVER)
    ball, metres = nearest(skeleton, touching, guard, BARREL_FROM)
    point = point_on_bat(skeleton, touching, metres)
    velocity = (point - point_on_bat(skeleton, just_before, metres)) * (frames_a_second / FELT_OVER)
    return Landing(blow.lands, GUARD[ball], velocity, fist=point_on_bat(skeleton, touching, 0.0), point=point)
