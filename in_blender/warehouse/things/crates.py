"""
The cover in the hall during the fight: stacks of wooden crates, and a pallet
piled with cardboard boxes. Both fill their cell and stand about as high as a
person's shoulders. Which of the two a thing is, its name says.

Nothing is stacked dead straight: each piece is turned and shifted a little, by
amounts that depend only on the thing's cell, so that the same layout always
gives the same picture.
"""

import math
import random

import bpy

from in_blender.warehouse.things import materials, models
from in_blender.warehouse.things.placing import frame_of

CRATE, BOX, PALLET = "wooden_crate_01", "cardboard_box_01", "pallet_01"
CRATE_LAYERS, BOX_LAYERS = 4, 4
PALLET_SCALE = 0.8              # the pallet is 1.2 m square as it comes
ASKEW_DEGREES, ASKEW_METRES = 2.0, 0.008
BOX_SPACING = 0.008             # room between neighbouring boxes, so that turning them a little does not push one into another


def build(scene: bpy.types.Scene, thing: dict) -> None:
    frame = frame_of(scene, thing)
    chance = random.Random(str(thing["cell"]))
    if "pallet" in thing["name"]:
        pallet_of_boxes(frame, chance)
    else:
        stack_of_crates(frame, chance)


def stack_of_crates(frame: bpy.types.Object, chance: random.Random) -> None:
    """Two crates to a layer, each layer laid across the one below; the top layer is a single crate."""
    size = models.size_of(CRATE)
    for layer in range(CRATE_LAYERS):
        crosswise = layer % 2 == 1
        sides = (-1, 1) if layer < CRATE_LAYERS - 1 else (chance.choice((-1, 1)),)
        for side in sides:
            across = side * (size.y / 2 + ASKEW_METRES)
            x, y = (across, 0.0) if crosswise else (0.0, across)
            turn = (90.0 if crosswise else 0.0) + chance.choice((0.0, 180.0))
            models.stand(CRATE, frame, x + askew(chance, ASKEW_METRES), y + askew(chance, ASKEW_METRES), layer * size.z,
                         turn + askew(chance, ASKEW_DEGREES))


def pallet_of_boxes(frame: bpy.types.Object, chance: random.Random) -> None:
    """Four boxes to a layer, set round the middle like the sails of a windmill; one is missing from the top layer."""
    models.bare(PALLET, materials.planks())
    models.stand(PALLET, frame, scale=PALLET_SCALE)
    size = models.size_of(BOX)
    floor = models.size_of(PALLET).z * PALLET_SCALE
    for layer in range(BOX_LAYERS):
        quarters = range(4) if layer < BOX_LAYERS - 1 else chance.sample(range(4), 3)
        for quarter in quarters:
            # The first box lies with its length along x, south-west of the middle; each next one a quarter turn on.
            turn = math.radians(90.0 * quarter)
            x, y = -size.x / 2 - BOX_SPACING, -size.y / 2 - BOX_SPACING
            centre_x, centre_y = x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn)
            facing = 90.0 * (quarter + 1) + chance.choice((0.0, 180.0)) + askew(chance, ASKEW_DEGREES)
            models.stand(BOX, frame, centre_x + askew(chance, ASKEW_METRES), centre_y + askew(chance, ASKEW_METRES),
                         floor + layer * size.z, facing)


def askew(chance: random.Random, most: float) -> float:
    return chance.uniform(-most, most)
