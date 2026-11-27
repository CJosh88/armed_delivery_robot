"""
The steel shelving of the storage room: one scanned rack per shelf cell, against
the wall behind it, with a package on the deck at the height of the robot's
camera for as long as the state has one lying in that cell.
"""

import bpy

from in_blender.warehouse.things import models, parcels
from in_blender.warehouse.things.items import Lying
from in_blender.warehouse.things.placing import FACE, frame_of

RACK = "worn_metal_rack"
PACKAGE_DECK = 0.92             # height of the rack's second deck from the floor
WALL_GAP = 0.02


def build(scene: bpy.types.Scene, thing: dict) -> Lying:
    frame = frame_of(scene, thing)
    y = FACE - WALL_GAP - models.size_of(RACK).y / 2
    models.stand(RACK, frame, y=y)
    return Lying(thing["cell"], parcels.one_of_each(frame, 0.0, y, PACKAGE_DECK))
