"""
The signs the robot finds its way by. Each is a rigid plate in its kind's
colours, with a printed border, screw heads in its corners and the thing's sign
text, word for word and line for line, as large as the plate allows.

Sizes and colours are those of the experiment's first, plainer renderer, which
the models under test were first run with: a sign must be no harder to read here.
"""

import math
import random

import bpy

from in_blender.warehouse.things import lettering, materials
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.shapes import Shape

WHITE, BLACK = srgb(245, 245, 242), srgb(20, 20, 20)
# kind: (width, height, plate colour, ink colour)
STYLES = {
    "door": (0.80, 0.50, srgb(30, 60, 120), WHITE),
    "desk": (0.70, 0.40, srgb(200, 40, 40), WHITE),
    "station": (0.90, 0.45, srgb(30, 110, 60), WHITE),
    "vending": (0.60, 0.30, srgb(230, 120, 30), WHITE),
    "terminal": (0.60, 0.26, srgb(20, 20, 30), srgb(90, 255, 120)),
    "port": (0.56, 0.28, srgb(250, 200, 40), BLACK),
    "alarm": (0.50, 0.26, srgb(200, 20, 20), WHITE),
}
THICKNESS = 0.003
PRINT_LIFT = 0.0003             # ink and border stand this far off the plate, so that they never flicker against it
# Shares of the plate's height.
CORNER, BORDER_INSET, BORDER_LINE, SCREW_INSET = 0.045, 0.035, 0.014, 0.085
# The text may fill this much of the plate's width and height (that renderer: 0.92 and 0.88,
# in a wider face with more room between its lines).
TEXT_WIDTH, TEXT_HEIGHT = 0.88, 0.80
SCREW_RADIUS, SCREW_HEIGHT = 0.0045, 0.002
WALL_STAND_OFF, SPACER_RADIUS = 0.004, 0.007    # a sign on a wall sits on a spacer behind each screw
MOST_TILT_DEGREES = 0.5                         # no sign hangs dead level


def sign(kind: str, text: str, parent: bpy.types.Object, back_centre: tuple, screws: bool = True,
         stands_off: float = 0.0) -> bpy.types.Object:
    """The sign of that kind on parent, looking along -y, the middle of its back at back_centre. With
    stands_off, spacers of that length hold it off whatever is behind it."""
    width, height, plate_colour, ink_colour = STYLES[kind]
    plate = materials.plastic(f"{kind} sign plate", plate_colour, roughness=0.36)
    ink = materials.plain(f"{kind} sign ink", ink_colour, roughness=0.5)
    front = -THICKNESS - PRINT_LIFT
    shape = Shape(f"{kind} sign")
    shape.plate((0.0, -THICKNESS / 2, 0.0), width, height, THICKNESS, CORNER * height, plate)
    inset = BORDER_INSET * height
    shape.rim((0.0, front, 0.0), width - 2 * inset, height - 2 * inset, CORNER * height, BORDER_LINE * height, ink)
    if screws:
        add_screws(shape, width, height, stands_off)
    board = shape.finish(parent, rounding=0.0006)
    board.location = back_centre
    lettering.write(text, TEXT_WIDTH * width, TEXT_HEIGHT * height, ink, board, (0.0, front, 0.0))
    return board


def wall_sign(kind: str, text: str, parent: bpy.types.Object, wall_y: float, height: float) -> bpy.types.Object:
    """The sign screwed to a wall whose face is at y = wall_y in the parent's frame, its middle at that height:
    a few millimetres off the wall on its spacers, and a touch out of level, the same way every time."""
    board = sign(kind, text, parent, (0.0, wall_y - WALL_STAND_OFF, height), stands_off=WALL_STAND_OFF)
    board.rotation_euler.y = math.radians(random.Random(text).uniform(-MOST_TILT_DEGREES, MOST_TILT_DEGREES))
    return board


def add_screws(shape: Shape, width: float, height: float, stands_off: float) -> None:
    """A screw head in each corner of the plate, and behind it the spacer, if the sign stands off."""
    reach_x, reach_z = width / 2 - SCREW_INSET * height, height / 2 - SCREW_INSET * height
    for x in (-reach_x, reach_x):
        for z in (-reach_z, reach_z):
            shape.bar((x, -THICKNESS, z), (x, -THICKNESS - SCREW_HEIGHT, z), SCREW_RADIUS, materials.zinc(),
                      end_radius=0.6 * SCREW_RADIUS, sides=12)
            if stands_off:
                shape.bar((x, 0.0, z), (x, stands_off, z), SPACER_RADIUS, materials.zinc(), sides=12)
