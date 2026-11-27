"""
What is screwed to a door leaf: lever handle and lock, kick plate, the body of
the closer, and on the exit door a push bar and a small wired-glass window.

All of it is placed in the leaf's frame: the hinge edge is x = 0, the face that
is pushed looks along -y, the face on the far side is y = 0, the floor is z = 0.
"""

import bpy

from in_blender.warehouse.things import materials
from in_blender.warehouse.things.shapes import Shape

HANDLE_HEIGHT, PUSH_BAR_HEIGHT = 0.96, 0.93
HANDLE_FROM_EDGE = 0.065            # from the leaf's free edge to the handle's axis
LEVER_LENGTH, LEVER_STANDS_OFF = 0.125, 0.055
KICK_PLATE_HEIGHT, KICK_PLATE_MARGIN = 0.2, 0.025
BAR_STANDS_OFF = 0.075              # the push bar's distance from the leaf
CLOSER_SIZE = (0.24, 0.046, 0.062)  # along the leaf, out of it, upright
CLOSER_FROM_HINGE = 0.2             # from the hinge edge to the middle of the closer's body
BEAD = 0.014                        # width of the strips that hold the glass
WIRE, WIRE_PITCH = 0.0007, 0.0125   # thickness of the wire in the glass, and the size of its squares


def lever_handle(shape: Shape, leaf_width: float, face_y: float, outward: float) -> None:
    """Handle and lock on one face of the leaf; outward is -1 on the pushed face and +1 on the far one."""
    steel = materials.brushed_steel()
    x, z = leaf_width - HANDLE_FROM_EDGE, HANDLE_HEIGHT
    grip_y = face_y + outward * LEVER_STANDS_OFF
    shape.bar((x, face_y, z), (x, face_y + outward * 0.009, z), 0.026, steel)
    shape.bar((x, face_y, z), (x, grip_y, z), 0.0105, steel)
    shape.bar((x + 0.0095, grip_y, z), (x - LEVER_LENGTH, grip_y, z), 0.0095, steel)
    lock_z = z - 0.078
    shape.bar((x, face_y, lock_z), (x, face_y + outward * 0.008, lock_z), 0.024, steel)
    shape.bar((x, face_y, lock_z), (x, face_y + outward * 0.011, lock_z), 0.0085, materials.zinc())


def kick_plate(shape: Shape, leaf_width: float, face_y: float, bottom: float) -> None:
    centre = (leaf_width / 2, face_y - 0.0008, bottom + KICK_PLATE_MARGIN + KICK_PLATE_HEIGHT / 2)
    shape.box(centre, (leaf_width - 2 * KICK_PLATE_MARGIN, 0.0016, KICK_PLATE_HEIGHT), materials.brushed_steel())


def closer_body(shape: Shape, face_y: float, top: float) -> tuple[float, float, float]:
    """The closer's housing near the top of the pushed face. Returns where its arm turns: the top of its spindle."""
    length, depth, height = CLOSER_SIZE
    centre = (CLOSER_FROM_HINGE, face_y - depth / 2, top - 0.035 - height / 2)
    shape.box(centre, CLOSER_SIZE, materials.plastic("closer cover", (0.33, 0.33, 0.34), roughness=0.3))
    spindle_x, spindle_top = centre[0] - 0.035, centre[2] + height / 2 + 0.012
    shape.bar((spindle_x, centre[1], centre[2]), (spindle_x, centre[1], spindle_top), 0.011, materials.zinc())
    return spindle_x, centre[1], spindle_top


def push_bar(shape: Shape, leaf_width: float, face_y: float) -> None:
    """A panic bar across the pushed face: a case at each end and the bar they carry."""
    steel, black = materials.brushed_steel(), materials.black_plastic()
    ends = (0.07, leaf_width - 0.07)
    for x, case_height in zip(ends, (0.13, 0.21)):          # the lock is in the taller case, at the free edge
        shape.box((x, face_y - 0.016, PUSH_BAR_HEIGHT), (0.062, 0.032, case_height), black)
        shape.box((x, face_y - 0.016 - BAR_STANDS_OFF / 2, PUSH_BAR_HEIGHT), (0.028, BAR_STANDS_OFF, 0.018), steel)
    bar_y = face_y - 0.016 - BAR_STANDS_OFF
    shape.bar((ends[0] - 0.02, bar_y, PUSH_BAR_HEIGHT), (ends[1] + 0.02, bar_y, PUSH_BAR_HEIGHT), 0.0135, steel)


def window_beads(shape: Shape, centre: tuple, width: float, height: float, leaf_thickness: float) -> None:
    """The strips that hold the glass in the leaf's opening, one frame of them on either face. centre is the
    middle of the opening, half way through the leaf."""
    x, y, z = centre
    steel = materials.painted_steel("glass bead", (0.05, 0.05, 0.052))
    for side in (-1, 1):
        shape.frame((x, y + side * (leaf_thickness / 2 + 0.002), z), width + BEAD, height + BEAD, BEAD, 0.008, steel)


def glazing(parent: bpy.types.Object, centre: tuple, width: float, height: float) -> None:
    """The pane itself: fire-rated glass with its square mesh of fine wire cast in."""
    x, y, z = centre
    shape = Shape("wired glass")
    shape.box(centre, (width, 0.006, height), materials.glass())
    wire = materials.plain("glass wire", (0.03, 0.03, 0.03), roughness=0.5, metallic=1.0)
    for number in range(1, round(width / WIRE_PITCH)):
        shape.box((x - width / 2 + number * WIRE_PITCH, y, z), (WIRE, WIRE, height), wire)
    for number in range(1, round(height / WIRE_PITCH)):
        shape.box((x, y, z - height / 2 + number * WIRE_PITCH), (width, WIRE, WIRE), wire)
    shape.finish(parent, rounding=0.0)
