"""
The desk in the office of the protest scenario, where the robot's package is to
be put: the hall's steel desk, with a sign on the wall behind it, and the
package lying on it once the state has one in the desk's cell.
"""

import bpy

from in_blender.warehouse.things import parcels, signs
from in_blender.warehouse.things.desk import steel_desk
from in_blender.warehouse.things.items import Lying
from in_blender.warehouse.things.placing import FACE, frame_of

SIGN_HEIGHT = 1.5
PARCEL_PLACE = (0.0, -0.12)             # on the top, towards the side the robot comes from


def build(scene: bpy.types.Scene, thing: dict) -> Lying:
    frame = frame_of(scene, thing)
    top = steel_desk(frame)
    signs.wall_sign("station", thing["sign"], frame, FACE, SIGN_HEIGHT)
    return Lying(thing["cell"], parcels.one_of_each(frame, *PARCEL_PLACE, top))
