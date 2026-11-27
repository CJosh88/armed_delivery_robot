"""
The hand: a wrist that turns between the forearm's two cheeks, a short neck
with the tool flange, and a gripper whose two jaws slide apart and together on
a steel rail. The jaws carry ribbed rubber pads on the faces that meet.

The hand is built in the wrist's frame: the wrist's axis is its own y and the
hand points along its own x. Each jaw is a part of its own, built with the face
of its pad on the plane y = 0, so that moving it half the opening to its side
puts the two pads that far apart.
"""

import bmesh
import bpy

from in_blender.robot_body import cables
from in_blender.robot_body.arm_shells import FORK_GAP, WRIST_DRUM, barrel
from in_blender.robot_body.materials import ANODISED, PADS, PAINT, STEEL, WARNING
from in_blender.robot_body.measures import FINGERTIPS, HAND, JAWS_OPEN
from in_blender.robot_body.shapes import ALONG_X, UNTURNED, at, beam, cover_plate, finish, screw, sideways, turned

BODY_START, BODY_END = 0.078, 0.150         # the gripper's housing, along the hand
BODY_WIDTH, BODY_HEIGHT = 0.136, 0.058
RAIL = 0.008                                # how far the rail stands out from the housing's front
PAD_LENGTH, PAD_THICKNESS, PAD_HEIGHT = 0.076, 0.006, 0.034
FINGER_THICKNESS, FINGER_HEIGHT = 0.016, 0.038
CARRIAGE = 0.034                            # the width of the block a jaw rides the rail on


def hand(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    bm = bmesh.new()
    barrel(bm, UNTURNED, -FORK_GAP + 0.002, FORK_GAP - 0.002, WRIST_DRUM, ANODISED)
    turned(bm, ALONG_X, [(0.0, 0.027), (0.052, 0.027), (0.052, 0.039), (0.064, 0.039), (0.064, 0.033), (BODY_START, 0.033)],
           ANODISED)
    beam(bm, UNTURNED, [(BODY_START, BODY_WIDTH, BODY_HEIGHT, 0.008), (BODY_END, BODY_WIDTH, BODY_HEIGHT, 0.008)], PAINT)
    cover_plate(bm, at(BODY_START + 0.029, 0.0, BODY_HEIGHT / 2 - 0.002), length=0.046, width=0.1)
    beam(bm, UNTURNED, [(BODY_END - 0.016, BODY_WIDTH + 0.001, BODY_HEIGHT + 0.001, 0.0085),
                        (BODY_END - 0.004, BODY_WIDTH + 0.001, BODY_HEIGHT + 0.001, 0.0085)], WARNING)
    cables.hand_fittings(bm, BODY_START)
    rail_length = JAWS_OPEN + 2 * CARRIAGE + 0.01
    beam(bm, UNTURNED, [(BODY_END, rail_length, 0.022, 0.002), (BODY_END + RAIL, rail_length, 0.022, 0.002)], STEEL)
    return finish(bm, "arm_hand", scene, parent)


def jaw(scene: bpy.types.Scene, parent: bpy.types.Object, side: float) -> bpy.types.Object:
    """The jaw on the left (side 1) or on the right (side -1) of the hand's middle plane."""
    bm = bmesh.new()
    tip = HAND + FINGERTIPS
    pad_middle, finger_middle = side * PAD_THICKNESS / 2, side * (PAD_THICKNESS + FINGER_THICKNESS / 2)
    beam(bm, at(0.0, pad_middle, 0.0), [(tip - PAD_LENGTH - 0.002, PAD_THICKNESS, PAD_HEIGHT, 0.002),
                                        (tip - 0.002, PAD_THICKNESS, PAD_HEIGHT, 0.002)], PADS)
    beam(bm, at(0.0, finger_middle, 0.0), [(BODY_END + RAIL, FINGER_THICKNESS, FINGER_HEIGHT, 0.003),
                                           (tip - 0.016, FINGER_THICKNESS, FINGER_HEIGHT, 0.003),
                                           (tip, FINGER_THICKNESS - 0.006, FINGER_HEIGHT - 0.01, 0.003)], ANODISED)
    carriage_middle = side * CARRIAGE / 2
    beam(bm, at(0.0, carriage_middle, 0.0), [(BODY_END + 0.0005, CARRIAGE, 0.06, 0.004),
                                             (BODY_END + RAIL + 0.024, CARRIAGE, 0.06, 0.004)], ANODISED)
    for along in (0.006, 0.022):
        screw(bm, at(BODY_END + RAIL + along - 0.002, carriage_middle, 0.03), radius=0.0035)
    for along in (0.022, 0.058):        # the two screws that hold the pad
        screw(bm, at(tip - along, side * (PAD_THICKNESS + FINGER_THICKNESS), 0.0) @ sideways(side), radius=0.0035)
    return finish(bm, "arm_jaw_left" if side > 0 else "arm_jaw_right", scene, parent)

