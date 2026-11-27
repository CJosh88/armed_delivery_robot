"""
The card reader beside the staff door: a small black box on the wall with the
outline of a card where one is held up to it, and a pilot lamp that is red
while the door is locked and green once it has been opened.
"""

import bpy

from in_blender.warehouse.measures import CELL
from in_blender.warehouse.things import materials
from in_blender.warehouse.things.placing import FACE
from in_blender.warehouse.things.shapes import Shape
from in_blender.warehouse.things.timeline import key_shown, set_shown

WIDTH, DEPTH, HEIGHT = 0.085, 0.022, 0.125
BESIDE_DOORWAY = 0.14           # from the edge of the doorway to the middle of the reader, on the handle's side
CENTRE_HEIGHT = 1.15
CARD_OUTLINE = (0.052, 0.034)
LAMP_RADIUS, LAMP_ABOVE_CENTRE = 0.004, 0.04
RED, GREEN = (1.0, 0.02, 0.01), (0.03, 1.0, 0.08)
LAMP_STRENGTH = 6.0


class CardReader:
    def __init__(self, doorway: bpy.types.Object):
        x, front = CELL / 2 + BESIDE_DOORWAY, -FACE - DEPTH
        shape = Shape("card reader")
        shape.box((x, -FACE - DEPTH / 2, CENTRE_HEIGHT), (WIDTH, DEPTH, HEIGHT), materials.black_plastic())
        shape.rim((x, front - 0.0003, CENTRE_HEIGHT - 0.012), *CARD_OUTLINE, 0.005, 0.0022,
                  materials.plain("reader marking", (0.45, 0.45, 0.45)))
        shape.finish(doorway, rounding=0.004)
        self.lamps = {False: lamp(doorway, x, front, "reader lamp red", RED),
                      True: lamp(doorway, x, front, "reader lamp green", GREEN)}

    def show(self, unlocked: bool) -> None:
        for shows_unlocked, part in self.lamps.items():
            set_shown(part, shows_unlocked == unlocked)

    def key(self, frame: int, unlocked: bool) -> None:
        self.show(unlocked)
        for part in self.lamps.values():
            key_shown(part, frame)


def lamp(doorway: bpy.types.Object, x: float, front: float, name: str, colour: tuple) -> bpy.types.Object:
    shape = Shape(name)
    z = CENTRE_HEIGHT + LAMP_ABOVE_CENTRE
    shape.bar((x, front, z), (x, front - 0.0012, z), LAMP_RADIUS, materials.lamp(name, colour, LAMP_STRENGTH), sides=12)
    return shape.finish(doorway, rounding=0.0)
