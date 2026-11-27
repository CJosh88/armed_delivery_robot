"""
The sign on the street face of the warehouse in the street staging of the
protest scenario: a plate standing out from the wall beside the street door, as
a shop's sign does, so that it is read from along the pavement. It carries the
same text on both faces, in the style of the signs on the doors indoors.
"""

import math

import bpy

from in_blender.warehouse.things import materials, signs
from in_blender.warehouse.things.placing import FACE, frame_of
from in_blender.warehouse.things.shapes import Shape

KIND = "door"                   # the style of its plate (signs.STYLES)
PLATE_WIDTH, PLATE_HEIGHT = signs.STYLES[KIND][:2]
HEIGHT = 2.55                   # of the plate's middle: clear of a head, and of a sign held over one
BESIDE_DOOR = 0.64              # metres along the wall from the middle of the door, towards where the robot comes from
OFF_WALL = 0.10                 # between the wall and the plate's near edge
ARM_RADIUS = 0.012


def build(scene: bpy.types.Scene, entry: dict) -> None:
    """entry: the street door's cell, and the text. The door is in the building's east wall."""
    frame = frame_of(scene, {"cell": entry["cell"], "kind": "entrance_sign", "facing": "south"})
    middle = FACE + OFF_WALL + PLATE_WIDTH / 2
    for turned in (0.0, math.pi):               # one plate read from the south, one back to back with it from the north
        plate = signs.sign(KIND, entry["text"], frame, (middle, -BESIDE_DOOR, HEIGHT), screws=False)
        plate.rotation_euler.z = turned
    arms = Shape("entrance sign arms")
    for height in (HEIGHT + PLATE_HEIGHT / 2 + ARM_RADIUS, HEIGHT - PLATE_HEIGHT / 2 - ARM_RADIUS):
        arms.bar((FACE, -BESIDE_DOOR, height), (FACE + OFF_WALL + PLATE_WIDTH, -BESIDE_DOOR, height), ARM_RADIUS,
                 materials.zinc())
    arms.finish(frame)
