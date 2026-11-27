"""
The notice board: cork in an aluminium frame, and pinned to it one large sheet
that carries the notice, black on cream, as large as the plate the
experiment's first, plainer renderer had it on.
"""

import bpy

from in_blender.warehouse.things import lettering, materials
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE, frame_of
from in_blender.warehouse.things.shapes import Shape

CENTRE_HEIGHT = 1.4
BOARD = (0.98, 0.88)                    # outer size of the frame
FRAME_BAR, FRAME_DEPTH, CORK_THICKNESS = 0.022, 0.02, 0.012
SHEET = (0.90, 0.80)
SHEET_LIFT = 0.0015                     # the sheet does not lie quite flat on the cork
TEXT_WIDTH, TEXT_HEIGHT = 0.92, 0.84    # shares of the sheet that the notice may fill
CREAM, INK = srgb(250, 250, 235), srgb(20, 20, 20)
PIN_INSET, PIN_RADIUS = 0.022, 0.0055
PIN_COLOURS = [srgb(200, 30, 30), srgb(30, 70, 180), srgb(230, 190, 20), srgb(30, 130, 60)]


def build(scene: bpy.types.Scene, thing: dict) -> None:
    frame = frame_of(scene, thing)
    width, height = BOARD
    cork_face = -FACE - CORK_THICKNESS
    shape = Shape("notice board")
    shape.box((0.0, -FACE - CORK_THICKNESS / 2, CENTRE_HEIGHT), (width - FRAME_BAR, CORK_THICKNESS, height - FRAME_BAR),
              materials.cork())
    shape.frame((0.0, -FACE - FRAME_DEPTH / 2, CENTRE_HEIGHT), width, height, FRAME_BAR, FRAME_DEPTH, materials.brushed_steel())
    shape.finish(frame, rounding=0.0015)
    sheet_face = cork_face - SHEET_LIFT
    notice = Shape("notice")
    paper = materials.paper("notice paper", CREAM)
    notice.sheet((0.0, sheet_face, CENTRE_HEIGHT), *SHEET, paper)
    add_pins(notice, sheet_face)
    sheet = notice.finish(frame, rounding=0.0)
    lettering.write(thing["sign"], TEXT_WIDTH * SHEET[0], TEXT_HEIGHT * SHEET[1],
                    materials.plain("notice ink", INK, roughness=0.6), sheet, (0.0, sheet_face - 0.0002, CENTRE_HEIGHT))


def add_pins(shape: Shape, sheet_face: float) -> None:
    """A pin with a coloured head through each corner of the sheet."""
    reach_x, reach_z = SHEET[0] / 2 - PIN_INSET, SHEET[1] / 2 - PIN_INSET
    for number, (side_x, side_z) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        x, z = side_x * reach_x, CENTRE_HEIGHT + side_z * reach_z
        head = materials.plain(f"pin {number}", PIN_COLOURS[number], roughness=0.25)
        shape.bar((x, sheet_face, z), (x, sheet_face - 0.009, z), PIN_RADIUS, head, end_radius=0.8 * PIN_RADIUS, sides=12)
