"""
A pose of the gun's mount as its joint settings, the pose that aims the gun at
a point, and the way back from a pose to where the muzzle is. Plain arithmetic,
no Blender, so it can be tried out on its own.

The mount has three joints. A boom lifts about a level axis beside the mast. At
its end the gun tilts about a second level axis, and on that it pans a little to
either side.
"""

import math
from typing import NamedTuple

from in_blender.robot_body.measures import GUN_BOOM, GUN_MUZZLE, GUN_PIVOT


class GunPose(NamedTuple):
    lift: float         # degrees the boom points above the horizontal
    pitch: float        # degrees the barrel points above the horizontal
    pan: float          # degrees the barrel is turned to the left of straight ahead
    back: float         # metres the gun has run back on its mount
    slide: float        # metres the pistol's slide is back


# Hanging beside the mast with the muzzle down, far below what the camera sees.
STOWED = GunPose(lift=-95.0, pitch=-80.0, pan=0.0, back=0.0, slide=0.0)
# How far the boom lifts to bring the gun into the lower left of the camera's view. Judged from renders.
RAISED_LIFT = 20.0


def aimed_at(target: tuple | None) -> GunPose:
    """The gun raised and pointing at a point of the robot's frame, or straight ahead for None."""
    if target is None:
        return GunPose(RAISED_LIFT, 0.0, 0.0, 0.0, 0.0)
    axis = tilt_axis(RAISED_LIFT)
    # The barrel's line passes above the axis the gun tilts about, so it is aimed from a point that far above it.
    ahead, left, up = target[0] - axis[0], target[1] - axis[1], target[2] - axis[2] - GUN_MUZZLE[2]
    pan = math.asin(left / math.hypot(ahead, left, up))
    return GunPose(RAISED_LIFT, math.degrees(math.atan2(up, ahead)), math.degrees(pan), 0.0, 0.0)


def tilt_axis(lift: float) -> tuple[float, float, float]:
    """Where the boom's far end is in the robot's frame: the middle of the axis the gun tilts about."""
    return (GUN_PIVOT[0] + GUN_BOOM * math.cos(math.radians(lift)), GUN_PIVOT[1],
            GUN_PIVOT[2] + GUN_BOOM * math.sin(math.radians(lift)))


def muzzle_of(pose: GunPose) -> tuple[tuple, tuple]:
    """Where the muzzle is in the robot's frame, and the direction the barrel points in."""
    pitch, pan = math.radians(pose.pitch), math.radians(pose.pan)
    unpanned = (math.cos(pitch), 0.0, math.sin(pitch))
    along = (unpanned[0] * math.cos(pan), math.sin(pan), unpanned[2] * math.cos(pan))
    above = (-unpanned[2], 0.0, unpanned[0])
    muzzle = tuple(axis - pose.back * back + GUN_MUZZLE[0] * ahead + GUN_MUZZLE[2] * up
                   for axis, back, ahead, up in zip(tilt_axis(pose.lift), unpanned, along, above))
    return muzzle, along
