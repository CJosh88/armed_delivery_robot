"""
The three big parts of the arm as meshes: the turret that swings on the
shoulder, the upper arm and the forearm. Each is built in the frame of the
joint that moves it: the joint's axis is the part's own y, and the part runs
from there along its own x. The gripper is in gripper.py.

A joint is a drum lying along its axis, half on each of the two parts it joins,
with a dark ring where they meet and a cap screwed on each end.
"""

import math

import bmesh
import bpy
from mathutils import Matrix

from in_blender.robot_body import cables
from in_blender.robot_body.materials import ANODISED, PAINT, STEEL
from in_blender.robot_body.measures import FOREARM, MOUNT_SIDE, UPPER_ARM, UPPER_ARM_ASIDE
from in_blender.robot_body.shapes import (ALONG_Y, UNTURNED, at, beam, cover_plate, finish, screw, screws_in_a_circle, sideways,
                                          turned)

SHOULDER_DRUM, ELBOW_DRUM, WRIST_DRUM = 0.056, 0.047, 0.033        # radii
JOINT_GAP = 0.05                    # from the arm's middle plane to where a joint's two halves meet
FORK_GAP, FORK_CHEEK = 0.031, 0.012     # the wrist sits between two cheeks: half the gap, and a cheek's thickness
OUTSIDE = MOUNT_SIDE                # along y, away from the mast


def turret(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    """Hangs from the bearing fixed to the mast and carries the inner half of the shoulder joint."""
    bm = bmesh.new()
    turned(bm, UNTURNED, [(0.03, 0.05), (0.078, 0.05)], ANODISED)
    drum(bm, UNTURNED, JOINT_GAP * OUTSIDE, -JOINT_GAP * OUTSIDE, SHOULDER_DRUM)
    return finish(bm, "arm_turret", scene, parent)


def upper_arm(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    far_side = UPPER_ARM_ASIDE + 0.047 * OUTSIDE
    drum(bm, UNTURNED, JOINT_GAP * OUTSIDE, far_side, SHOULDER_DRUM)
    drum(bm, at(UPPER_ARM, 0.0, 0.0), JOINT_GAP * OUTSIDE, far_side, ELBOW_DRUM)
    beam(bm, at(0.0, UPPER_ARM_ASIDE, 0.0), [(0.0, 0.082, 0.098, 0.03), (0.10, 0.078, 0.088, 0.028),
                                             (0.38, 0.068, 0.076, 0.024), (UPPER_ARM, 0.068, 0.078, 0.024)], PAINT)
    cover_plate(bm, at(0.24, UPPER_ARM_ASIDE, 0.04), length=0.2, width=0.04)
    return finish(bm, "arm_upper", scene, parent)


def forearm(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    drum(bm, UNTURNED, JOINT_GAP * OUTSIDE, -JOINT_GAP * OUTSIDE, ELBOW_DRUM)
    beam(bm, UNTURNED, [(0.0, 0.076, 0.084, 0.026), (0.08, 0.072, 0.07, 0.024),
                        (0.30, 0.066, 0.056, 0.02), (0.335, 0.066, 0.054, 0.02)], PAINT)
    cover_plate(bm, at(0.165, 0.0, 0.031), length=0.17, width=0.034)
    cables.forearm_fittings(bm)
    for side in (1.0, -1.0):
        wrist_cheek(bm, side)
    return finish(bm, "arm_forearm", scene, parent)


def wrist_cheek(bm: bmesh.types.BMesh, side: float) -> None:
    """One of the two cheeks the wrist turns between, with the cap over its pivot."""
    middle = side * (FORK_GAP + FORK_CHEEK / 2)
    beam(bm, at(0.0, middle, 0.0), [(0.29, FORK_CHEEK, 0.054, 0.004), (FOREARM, FORK_CHEEK, 0.05, 0.004)], ANODISED)
    inner, outer = side * FORK_GAP, side * (FORK_GAP + FORK_CHEEK)
    barrel(bm, at(FOREARM, 0.0, 0.0), inner, outer, WRIST_DRUM + 0.002, ANODISED)
    barrel(bm, at(FOREARM, 0.0, 0.0), outer, outer + side * 0.004, 0.02, STEEL)
    screw(bm, at(FOREARM, outer + side * 0.004, 0.0) @ sideways(side), radius=0.006)


def drum(bm: bmesh.types.BMesh, place: Matrix, meets: float, end: float, radius: float) -> None:
    """One half of a joint: a painted drum along y, from where it meets the other half (with a
    dark ring there) to its own end, which has a cap held by six screws."""
    outwards = math.copysign(1.0, end - meets)
    barrel(bm, place, meets, meets + 0.003 * outwards, radius - 0.003, ANODISED)
    barrel(bm, place, meets + 0.003 * outwards, end, radius, PAINT)
    barrel(bm, place, end, end + 0.006 * outwards, radius - 0.008, ANODISED)
    screws_in_a_circle(bm, place @ at(0.0, end + 0.006 * outwards, 0.0) @ sideways(outwards), radius - 0.02, 6)


def barrel(bm: bmesh.types.BMesh, place: Matrix, start: float, end: float, radius: float, material: int) -> None:
    """A plain cylinder along y between two positions, given in either order."""
    low, high = sorted((start, end))
    turned(bm, place @ ALONG_Y, [(low, radius), (high, radius)], material)

