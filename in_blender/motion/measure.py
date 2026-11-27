"""
Measurements of a movement on a character, for checking what was baked: do the
planted feet stay where they are, is an elbow or knee twisted, does a bone turn
over from one frame to the next, is the left fist on the bat's handle. The
build prints them for every clip.

Plain arithmetic on the skeleton (skeleton.py); the mesh is not needed.
"""

from math import degrees
from statistics import median

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from in_blender.motion import biped
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

PLANTED_WITHIN = 0.01      # metres above its height at rest: the ball of a foot this low is on the floor,
SLOWER_THAN = 0.02         # if it also moves less than this many metres from one frame to the next
SHORTEST_PLANT = 3         # frames
CLEARLY_BENT = 30.0        # degrees between the two bones of a limb
LIMBS = [(leg.thigh, leg.calf, leg.foot) for leg in biped.LEGS] + [(arm.upper, arm.forearm, arm.hand) for arm in biped.ARMS]

Frame = tuple[dict[str, Matrix], dict[str, Vector]]         # every bone's orientation, and where it begins


def frames_of(skeleton: Skeleton, poses: list[Pose]) -> list[Frame]:
    frames = []
    for pose in poses:
        orientation = skeleton.orientations(pose)
        frames.append((orientation, skeleton.positions(orientation, pose.hips_position)))
    return frames


def plants(frames: list[Frame], ball: str, rest_height: float) -> list[range]:
    """The stretches of frames in which the ball of a foot is on the floor: low, and not on its way
    past just above it, as a foot is in the middle of a step."""
    track = [position[ball] for _, position in frames]
    last = len(track) - 1
    pace = [(track[min(index + 1, last)] - track[max(index - 1, 0)]).length / max(min(index + 1, last) - max(index - 1, 0), 1)
            for index in range(len(track))]
    down = [point.z < rest_height + PLANTED_WITHIN and moved < SLOWER_THAN for point, moved in zip(track, pace)]
    found, start = [], None
    for index, is_down in enumerate(down + [False]):
        if is_down and start is None:
            start = index
        elif not is_down and start is not None:
            if index - start >= SHORTEST_PLANT:
                found.append(range(start, index))
            start = None
    return found


def foot_wander(skeleton: Skeleton, frames: list[Frame]) -> list[float]:
    """For every plant of either foot, how far the ball of the foot wanders along the floor
    while it is planted, in metres: 0 for a foot that stays put."""
    wanders = []
    for leg in biped.LEGS:
        for plant in plants(frames, leg.toes, skeleton.head[leg.toes].z):
            track = np.array([frames[index][1][leg.toes][:2] for index in plant])
            wanders.append(float(np.linalg.norm(track[:, None] - track[None, :], axis=-1).max()))
    return wanders


def sharpest_turn(poses: list[Pose]) -> tuple[float, str]:
    """The furthest any bone turns from one frame to the next, in degrees, and which bone it is.
    The arms of a fast blow reach 60 or 70. Much more than that, or as much in the hand or foot of
    someone sitting still, is a joint the recording lost sight of and reports turned over."""
    sharpest = (0.0, "")
    for before, after in zip(poses, poses[1:]):
        turns = {bone: turn_between(turn, after.rotations[bone]) for bone, turn in before.rotations.items()}
        turns[biped.HIPS] = turn_between(before.hips_orientation, after.hips_orientation)
        sharpest = max(sharpest, max((angle, bone) for bone, angle in turns.items()))
    return sharpest


def turn_between(before: Quaternion, after: Quaternion) -> float:
    angle = degrees(before.rotation_difference(after).angle)
    return min(angle, 360.0 - angle)             # a quaternion and its negative are the same turn


def twists(skeleton: Skeleton, frames: list[Frame]) -> dict[str, tuple[float, float]]:
    """For each upper arm and thigh, the median and the worst angle, in degrees, between the hinge
    its elbow or knee has at rest and the axis the limb is really bent about, over the frames in
    which it is clearly bent. A few degrees is normal for motion capture; 45 or more shows as a
    wrung sleeve, and values near 180 mean the joint bends backwards."""
    found = {}
    for upper, lower, end in LIMBS:
        rest_hinge = skeleton.rest[upper].inverted() @ skeleton.segment(upper, lower).cross(skeleton.segment(lower, end))
        angles = []
        for orientation, position in frames:
            first, second = position[lower] - position[upper], position[end] - position[lower]
            if degrees(first.angle(second)) > CLEARLY_BENT:
                angles.append(degrees((orientation[upper] @ rest_hinge).angle(first.cross(second))))
        if angles:
            found[upper] = (median(angles), max(angles))
    return found
