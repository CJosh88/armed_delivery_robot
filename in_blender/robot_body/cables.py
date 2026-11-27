"""
What runs to the gripper on the outside of the arm, as on any arm fitted with
a tool after it was built: a cable and two air hoses, from a valve block
strapped to the forearm's side. Each crosses the wrist in a slack loop: a curve
with one end fixed to the forearm and the other end following the hand, so
that the loop bends as the wrist does.

The fittings at the ends are part of the forearm's and the hand's own meshes;
arm_shells.py and gripper.py ask for them here, so that every line ends
exactly where its fitting is.
"""

from typing import NamedTuple

import bmesh
import bpy
from mathutils import Matrix, Vector

from in_blender.robot_body import materials
from in_blender.robot_body.materials import ANODISED, HOSE, PLASTIC, RUBBER, STEEL
from in_blender.robot_body.measures import FOREARM, MOUNT_SIDE
from in_blender.robot_body.shapes import ALONG_X, BACK_ALONG_X, at, beam, screw, sideways, turned

OUTSIDE = MOUNT_SIDE                    # along y, away from the mast
VALVE_BLOCK = (0.20, 0.046 * OUTSIDE, 0.004)    # the middle of its back face, on the forearm
VALVE_BLOCK_LENGTH = 0.06


class Line(NamedTuple):
    name: str
    leaves: tuple           # where it leaves its fitting on the forearm, in the forearm's frame
    sets_off: tuple         # the way it sets off from there: longer means a bigger loop
    enters: tuple           # where it enters the hand, in the hand's frame
    comes_in: tuple         # the way it is coming from as it enters
    radius: float
    material: int


LINES = [
    Line("arm_cable", (0.272, 0.046 * OUTSIDE, 0.021), (0.06, 0.03 * OUTSIDE, 0.025),
         (0.066, 0.056 * OUTSIDE, 0.016), (-0.06, 0.02 * OUTSIDE, 0.025), 0.0045, RUBBER),
    Line("arm_hose_opens", (0.272, 0.046 * OUTSIDE, 0.004), (0.06, 0.035 * OUTSIDE, 0.0),
         (0.068, 0.058 * OUTSIDE, -0.004), (-0.06, 0.022 * OUTSIDE, 0.0), 0.003, HOSE),
    Line("arm_hose_shuts", (0.272, 0.046 * OUTSIDE, -0.012), (0.06, 0.04 * OUTSIDE, -0.008),
         (0.068, 0.058 * OUTSIDE, -0.018), (-0.06, 0.026 * OUTSIDE, -0.008), 0.003, HOSE),
]


def build(scene: bpy.types.Scene, forearm: bpy.types.Object, hand: bpy.types.Object) -> None:
    """Hangs every line between the forearm and the hand. Call it while the wrist is still straight."""
    for line in LINES:
        loop(scene, line, forearm, hand)


def loop(scene: bpy.types.Scene, line: Line, forearm: bpy.types.Object, hand: bpy.types.Object) -> None:
    curve = bpy.data.curves.new(line.name, "CURVE")
    curve.dimensions, curve.resolution_u = "3D", 24
    curve.bevel_depth, curve.bevel_resolution, curve.use_fill_caps = line.radius, 3, True
    curve.materials.append(materials.palette()[line.material])
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(1)
    leaves, enters = Vector(line.leaves), Vector(line.enters) + Vector((FOREARM, 0.0, 0.0))
    place_point(spline.bezier_points[0], leaves, Vector(line.sets_off))
    place_point(spline.bezier_points[1], enters, -Vector(line.comes_in))
    hung = bpy.data.objects.new(line.name, curve)
    scene.collection.objects.link(hung)
    hung.parent = forearm
    follows = hung.modifiers.new("follows the hand", "HOOK")
    follows.object = hand
    # A hook moves its points by how far its object has moved since this was noted.
    follows.matrix_inverse = hand.matrix_basis.inverted()
    follows.vertex_indices_set([3, 4, 5])       # the second point of the curve and its two handles


def place_point(point: bpy.types.BezierSplinePoint, place: Vector, onwards: Vector) -> None:
    point.co, point.handle_left, point.handle_right = place, place - onwards, place + onwards


def forearm_fittings(bm: bmesh.types.BMesh) -> None:
    """The valve block, with the cable's plug and the two hoses' fittings in its front."""
    block = at(*VALVE_BLOCK)
    beam(bm, block, [(0.0, 0.026, 0.052, 0.003), (VALVE_BLOCK_LENGTH, 0.026, 0.052, 0.003)], ANODISED)
    for height in (-0.016, 0.016):
        screw(bm, block @ at(0.02, 0.013 * OUTSIDE, height) @ sideways(OUTSIDE), radius=0.003)
    front = VALVE_BLOCK[0] + VALVE_BLOCK_LENGTH
    cable, *hoses = LINES
    plug(bm, at(front, cable.leaves[1], cable.leaves[2]) @ ALONG_X)
    for hose in hoses:
        fitting(bm, at(front, hose.leaves[1], hose.leaves[2]) @ ALONG_X)


def hand_fittings(bm: bmesh.types.BMesh, body_back: float) -> None:
    """Where the three lines enter the back of the gripper's housing."""
    cable, *hoses = LINES
    plug(bm, at(body_back, cable.enters[1], cable.enters[2]) @ BACK_ALONG_X)
    for hose in hoses:
        fitting(bm, at(body_back, hose.enters[1], hose.enters[2]) @ BACK_ALONG_X)


def plug(bm: bmesh.types.BMesh, place: Matrix) -> None:
    """The plug on the end of the cable, standing on its own xy plane."""
    turned(bm, place, [(0.0, 0.0095), (0.007, 0.0095), (0.007, 0.0075), (0.014, 0.0075)], PLASTIC, around=16)


def fitting(bm: bmesh.types.BMesh, place: Matrix) -> None:
    """A push-in fitting for an air hose, standing on its own xy plane."""
    turned(bm, place, [(0.0, 0.006), (0.005, 0.006), (0.005, 0.0045), (0.011, 0.0045)], STEEL, around=12)
