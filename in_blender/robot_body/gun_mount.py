"""
The gun's mount, three parts hung on one another: a bracket clamped to the
mast, a boom that lifts about a level axis on the bracket, and a cradle at the
boom's end that tilts the gun and carries the turntable it pans on.

The joints are built as the arm's are (arm_shells.py), only smaller. The boom
and the cradle are each built in the frame of the joint that moves them.
"""

import bmesh
import bpy

from in_blender.robot_body.arm_shells import drum
from in_blender.robot_body.materials import ANODISED, PAINT
from in_blender.robot_body.measures import (GUN_BOOM, GUN_BOOM_ASIDE, GUN_PIVOT, GUN_TURNTABLE, MAST_BEHIND, MAST_SIDE,
                                            MOUNT_SIDE)
from in_blender.robot_body.shapes import ACROSS, UNTURNED, UPRIGHT, at, beam, cover_plate, finish, turned

PIVOT_DRUM, TILT_DRUM = 0.040, 0.030        # radii
OUTSIDE = -MOUNT_SIDE                       # along y, away from the mast
JOINT_GAP = 0.03 * OUTSIDE                  # from the gun's plane to where a joint's two halves meet
BOOM_FAR_SIDE = GUN_BOOM_ASIDE + 0.024 * OUTSIDE
COLLAR = MAST_SIDE + 0.024


def bracket(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    """A collar round the mast, a stub out to the side, and on it the inner half of the joint the boom lifts about."""
    bm = bmesh.new()
    drum(bm, at(*GUN_PIVOT), JOINT_GAP, -JOINT_GAP, PIVOT_DRUM)
    joint_end = GUN_PIVOT[1] - JOINT_GAP
    beam(bm, at(-MAST_BEHIND, min(0.0, joint_end), GUN_PIVOT[2]) @ ACROSS,
         [(0.0, 0.05, 0.05, 0.01), (abs(joint_end), 0.05, 0.05, 0.01)], PAINT)
    beam(bm, at(-MAST_BEHIND, 0.0, GUN_PIVOT[2] - 0.03) @ UPRIGHT,
         [(0.0, COLLAR, COLLAR, 0.01), (0.06, COLLAR, COLLAR, 0.01)], PAINT)
    return finish(bm, "gun_bracket", scene, parent)


def boom(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    drum(bm, UNTURNED, JOINT_GAP, BOOM_FAR_SIDE, PIVOT_DRUM)
    drum(bm, at(GUN_BOOM, 0.0, 0.0), JOINT_GAP, BOOM_FAR_SIDE, TILT_DRUM)
    beam(bm, at(0.0, GUN_BOOM_ASIDE, 0.0), [(0.0, 0.044, 0.07, 0.016), (0.08, 0.042, 0.056, 0.014),
                                            (GUN_BOOM, 0.04, 0.05, 0.014)], PAINT)
    cover_plate(bm, at(0.21, GUN_BOOM_ASIDE, 0.026), length=0.14, width=0.026)
    return finish(bm, "gun_boom", scene, parent)


def cradle(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    """The inner half of the tilt joint, with the turntable the gun's clamp stands on."""
    bm = bmesh.new()
    drum(bm, UNTURNED, JOINT_GAP, -JOINT_GAP, TILT_DRUM)
    turned(bm, UNTURNED, [(TILT_DRUM - 0.006, 0.032), (GUN_TURNTABLE, 0.032)], ANODISED)
    return finish(bm, "gun_cradle", scene, parent)
