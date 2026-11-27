"""
What stands on the base: the mast, the head at its top that the camera looks
out of, and the bracket the arm hangs from.

The camera itself belongs to camera_rig.py. The head is built round the point
where the camera is, and no part of it comes in front of that point.
"""

import math

import bmesh
import bpy
from mathutils import Matrix

from in_blender.camera_rig import CAMERA_HEIGHT
from in_blender.robot_body.materials import ALUMINIUM, ANODISED, GLASS, LAMP, PAINT, PLASTIC, RUBBER
from in_blender.robot_body.measures import (BASE_HEIGHT, HEAD_DEPTH, HEAD_HEIGHT, HEAD_WIDTH, LENS_SET_BACK, MAST_BEHIND,
                                            MAST_SIDE, SHOULDER)
from in_blender.robot_body.shapes import ALONG_X, UPRIGHT, at, beam, finish, loft, screw, turned

GROOVE_WIDTH, GROOVE_DEPTH = 0.008, 0.007
BEARING_BOTTOM, BEARING_TOP = 0.078, 0.112        # the arm's fixed bearing, above the point the shoulder turns about
HEAD_BOTTOM = CAMERA_HEIGHT - HEAD_HEIGHT / 2


def build(scene: bpy.types.Scene, parent: bpy.types.Object) -> None:
    bm = bmesh.new()
    mast(bm)
    head(bm)
    arm_bracket(bm)
    finish(bm, "robot_mast", scene, parent)


def mast(bm: bmesh.types.BMesh) -> None:
    """A length of grooved aluminium profile on a painted foot, with the cable to the head clipped to its back."""
    place = at(-MAST_BEHIND, 0.0, 0.0) @ UPRIGHT
    outline = grooved_square(MAST_SIDE)
    loft(bm, place, [(BASE_HEIGHT, outline), (HEAD_BOTTOM + 0.01, outline)], ALUMINIUM)
    beam(bm, place, [(BASE_HEIGHT - 0.002, 0.15, 0.15, 0.03), (BASE_HEIGHT + 0.03, 0.15, 0.15, 0.03),
                     (BASE_HEIGHT + 0.055, 0.105, 0.105, 0.016)], PAINT)
    for across in (-0.055, 0.055):
        for along in (-0.055, 0.055):
            screw(bm, at(-MAST_BEHIND + along, across, BASE_HEIGHT + 0.03), radius=0.005)
    cable = at(-MAST_BEHIND - MAST_SIDE / 2 - 0.011, 0.0, 0.0)
    turned(bm, cable, [(BASE_HEIGHT + 0.05, 0.009), (HEAD_BOTTOM + 0.01, 0.009)], RUBBER, around=16)
    for height in (0.42, 0.68, 0.94):
        beam(bm, cable @ at(0.0, 0.0, height) @ UPRIGHT, [(0.0, 0.034, 0.03, 0.004), (0.014, 0.034, 0.03, 0.004)], PLASTIC)


def grooved_square(side: float) -> list[tuple]:
    """The outline of an aluminium profile: a square with a groove down the middle of each face."""
    half, groove = side / 2, GROOVE_WIDTH / 2
    face = [(half, -half), (half, -groove), (half - GROOVE_DEPTH, -groove), (half - GROOVE_DEPTH, groove), (half, groove)]
    outline = []
    for _ in range(4):
        outline += face
        face = [(-z, y) for y, z in face]       # the next face is the same one a quarter turn on
    return outline


def head(bm: bmesh.types.BMesh) -> None:
    """A rounded housing with the lens in the middle of its flat front."""
    front, back = -LENS_SET_BACK, -LENS_SET_BACK - HEAD_DEPTH
    centre = at(0.0, 0.0, CAMERA_HEIGHT)
    beam(bm, centre, [(back, HEAD_WIDTH - 0.05, HEAD_HEIGHT - 0.05, 0.016), (back + 0.02, HEAD_WIDTH, HEAD_HEIGHT, 0.03),
                      (front - 0.004, HEAD_WIDTH, HEAD_HEIGHT, 0.03)], PAINT)
    beam(bm, centre, [(front - 0.005, HEAD_WIDTH - 0.012, HEAD_HEIGHT - 0.012, 0.025),
                      (front - 0.001, HEAD_WIDTH - 0.012, HEAD_HEIGHT - 0.012, 0.025)], PLASTIC)
    lens = centre @ at(front - 0.001, 0.0, 0.0) @ ALONG_X
    turned(bm, lens, [(0.0, 0.034), (0.004, 0.034), (0.004, 0.027), (0.0012, 0.024)], ANODISED)
    turned(bm, lens, [(0.0012, 0.024), (0.0024, 0.014), (0.0028, 0.0)], GLASS)
    turned(bm, centre @ at(front - 0.001, 0.06, 0.035) @ ALONG_X, [(0.0, 0.003), (0.0012, 0.003)], LAMP, around=12)
    for side in (1.0, -1.0):        # a vent of three slots in each side
        for slot in (-0.018, 0.0, 0.018):
            beam(bm, centre @ at(back + 0.03, side * HEAD_WIDTH / 2, slot),
                 [(0.0, 0.004, 0.006, 0.001), (0.05, 0.004, 0.006, 0.001)], PLASTIC)


def arm_bracket(bm: bmesh.types.BMesh) -> None:
    """The bearing the arm's turret hangs from, and the bar that holds it out from the mast."""
    shoulder = at(*SHOULDER)
    turned(bm, shoulder, [(BEARING_BOTTOM - 0.004, 0.053), (BEARING_BOTTOM, 0.053)], ANODISED)
    turned(bm, shoulder, [(BEARING_BOTTOM, 0.058), (BEARING_TOP, 0.058)], PAINT)
    from_mast = (SHOULDER[0] + MAST_BEHIND, SHOULDER[1])
    towards_bearing = Matrix.Rotation(math.atan2(from_mast[1], from_mast[0]), 4, "Z")
    bar_height = SHOULDER[2] + BEARING_TOP - 0.02
    beam(bm, at(-MAST_BEHIND, 0.0, bar_height) @ towards_bearing,
         [(0.0, 0.07, 0.036, 0.008), (math.hypot(*from_mast), 0.07, 0.036, 0.008)], PAINT)
    beam(bm, at(-MAST_BEHIND, 0.0, bar_height - 0.03) @ UPRIGHT,
         [(0.0, MAST_SIDE + 0.024, MAST_SIDE + 0.024, 0.01), (0.06, MAST_SIDE + 0.024, MAST_SIDE + 0.024, 0.01)], PAINT)
    for across in (-0.02, 0.02):
        screw(bm, at(*SHOULDER) @ at(0.0, across, BEARING_TOP), radius=0.005)
