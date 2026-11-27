"""
What of the robot a bat can land on: its mast and the head on top of it, as
round pieces (bat_in_hand.Ball) where the robot has them at a moment of the
shot. Below the mast's middle the base, the folded arm and the gun are in the
way of any swing, so nothing is aimed there.
"""

from mathutils import Vector

from in_blender.acting.bat_in_hand import Ball
from in_blender.camera_rig import CAMERA_HEIGHT
from in_blender.robot_body.measures import HEAD_DEPTH, HEAD_HEIGHT, HEAD_WIDTH, LENS_SET_BACK, MAST_BEHIND

MAST_RADIUS = 0.045                 # metres: a little more than half the side of its square profile
MAST_FROM, MAST_EVERY = 0.50, 0.04  # metres above the floor of the lowest piece, and from one piece to the next
HEAD_RADIUS = HEAD_DEPTH / 2
HEAD_MIDDLE = -LENS_SET_BACK - HEAD_DEPTH / 2       # metres ahead of the point the robot turns about
MAST_TOP = CAMERA_HEIGHT - HEAD_RADIUS
TOP_RADIUS = 0.03                   # of the small pieces laid out under the head's top, where a bat lands
TOP_ROWS, TOP_COLUMNS = 3, 4        # how many of them from front to back, and from side to side


def body(around, seconds: float) -> list[Ball]:
    """The mast and the head as the robot has them at that moment. The head is a box: three
    pieces side by side fill it, and a layer of small ones squares off its top out to the edges."""
    heights = [MAST_FROM + number * MAST_EVERY for number in range(round((MAST_TOP - MAST_FROM) / MAST_EVERY) + 1)]
    mast = [Ball(around.of_robot(seconds, (-MAST_BEHIND, 0.0, height)), MAST_RADIUS) for height in heights]
    aside = HEAD_WIDTH / 2 - HEAD_RADIUS
    head = [Ball(around.of_robot(seconds, (HEAD_MIDDLE, side * aside, CAMERA_HEIGHT)), HEAD_RADIUS) for side in (-1, 0, 1)]
    top = [Ball(around.of_robot(seconds, (HEAD_MIDDLE + ahead, left, CAMERA_HEIGHT + HEAD_HEIGHT / 2 - TOP_RADIUS)), TOP_RADIUS)
           for ahead in spread(HEAD_DEPTH / 2 - TOP_RADIUS, TOP_ROWS) for left in spread(HEAD_WIDTH / 2 - TOP_RADIUS, TOP_COLUMNS)]
    return mast + head + top


def spread(furthest: float, count: int) -> list[float]:
    """So many places evenly from one side of a middle to the other, the outer ones that far from it."""
    return [furthest * (2 * number / (count - 1) - 1) for number in range(count)]


def mast(around, seconds: float, height: float) -> Vector:
    """The middle of the mast at that height."""
    return around.of_robot(seconds, (-MAST_BEHIND, 0.0, height))


def top_of_head(around, seconds: float) -> Vector:
    """The middle of the head's top."""
    return around.of_robot(seconds, (HEAD_MIDDLE, 0.0, CAMERA_HEIGHT + HEAD_HEIGHT / 2))
