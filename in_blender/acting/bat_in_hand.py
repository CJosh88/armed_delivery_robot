"""
Where the bat is in a pose of whoever holds it in the right fist, and whether
it touches something. Plain arithmetic on the motion library's poses: this is
how a blow is stopped where it lands instead of going through its target.
"""

from typing import NamedTuple

from mathutils import Vector, geometry

from in_blender.motion import grip
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton
from in_blender.people import bat

BEYOND_THE_FIST = bat.LENGTH - bat.HELD_AT      # metres of bat from the middle of the fist to its far end
THICKNESS = 0.03                                # the barrel's radius, near enough


class Ball(NamedTuple):
    """A round piece of something a bat can hit."""
    centre: Vector
    radius: float


def point_on_bat(skeleton: Skeleton, pose: Pose, metres: float) -> Vector:
    """The point of the bat's axis so many metres beyond the middle of the fist."""
    fist, points = grip.handle_in(skeleton, pose, "R")
    return fist + points * metres


def touches(skeleton: Skeleton, pose: Pose, balls: list[Ball], from_metres: float) -> bool:
    """Whether the bat, from so many metres beyond the fist to its far end, is in any of the balls."""
    start, end = point_on_bat(skeleton, pose, from_metres), point_on_bat(skeleton, pose, BEYOND_THE_FIST)
    return any(distance_to_stretch(start, end, ball.centre) < ball.radius + THICKNESS for ball in balls)


def nearest(skeleton: Skeleton, pose: Pose, balls: list[Ball], from_metres: float) -> tuple[int, float]:
    """Which of the balls the bat, from so many metres beyond the fist to its far end, is nearest
    to, and how many metres beyond the fist the bat is nearest to it."""
    start, end = point_on_bat(skeleton, pose, from_metres), point_on_bat(skeleton, pose, BEYOND_THE_FIST)
    gaps = [distance_to_stretch(start, end, ball.centre) - ball.radius for ball in balls]
    ball = gaps.index(min(gaps))
    return ball, from_metres + share_along(start, end, balls[ball].centre) * (BEYOND_THE_FIST - from_metres)


def distance_to_stretch(start: Vector, end: Vector, point: Vector) -> float:
    return (start.lerp(end, share_along(start, end, point)) - point).length


def share_along(start: Vector, end: Vector, point: Vector) -> float:
    """How far along a stretch, from 0 at its start to 1 at its end, it is nearest to a point."""
    _, share = geometry.intersect_point_line(point, start, end)
    return min(max(share, 0.0), 1.0)
