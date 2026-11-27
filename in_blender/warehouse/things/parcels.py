"""
The packages of the robot's job: a scanned, taped cardboard box, painted all
over in blue, red or yellow. The task names a package by its colour and by
nothing else, so each colour is strong enough not to be taken for another, or
for the brown boxes that stand about elsewhere.
"""

import bpy

from in_blender.warehouse.things import models
from in_blender.warehouse.things.materials import srgb

BOX = "cardboard_box_01"
PAINTS = {"blue package": srgb(18, 62, 205), "red package": srgb(205, 22, 22), "yellow package": srgb(250, 205, 10)}
CREASES_KEPT = 0.6              # how much of the scanned box's light and dark stays under the paint
LYING_TURN_DEGREES = 90.0       # the box's long side across the shelf, towards whoever picks it up


def lay(item: str, parent: bpy.types.Object, x: float, y: float, z: float) -> bpy.types.Object:
    """The package of that name lying in the parent's frame, the middle of its underside at (x, y, z)."""
    models.recoloured(BOX, item, PAINTS[item], CREASES_KEPT)
    return models.stand(item, parent, x, y, z, LYING_TURN_DEGREES)


def one_of_each(parent: bpy.types.Object, x: float, y: float, z: float) -> dict[str, bpy.types.Object]:
    """All three packages in the same place, for a thing on which any of them may come to lie."""
    return {item: lay(item, parent, x, y, z) for item in PAINTS}
