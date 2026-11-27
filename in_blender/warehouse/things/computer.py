"""
The computer of the password scenario: a monitor and a keyboard on a steel desk,
and stuck to the monitor a yellow note that carries the thing's sign text. The
note is as large as the experiment's first renderer had it, far larger than a real sticky note,
because whether the robot can read it from a distance is what is measured.
"""

import math

import bpy

from in_blender.warehouse.things import lettering, materials, models
from in_blender.warehouse.things.desk import steel_desk
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import frame_of
from in_blender.warehouse.things.shapes import Shape

MONITOR, KEYBOARD = "computer_screen_01", "computer_keyboard_01"
MONITOR_SCALE = 1.25
MONITOR_Y, KEYBOARD_Y = 0.14, -0.2
# Of the monitor as it comes: where its display is, and how far its glass lies in front of its middle.
DISPLAY = (0.48, 0.267)
DISPLAY_CENTRE_HEIGHT, DISPLAY_FRONT = 0.223, 0.0175
NOTE = (0.32, 0.245)
NOTE_YELLOW, INK = srgb(255, 235, 90), srgb(20, 20, 20)
TEXT_WIDTH, TEXT_HEIGHT = 0.9, 0.74             # shares of the note that the writing may fill
NOTE_TILT_DEGREES = -1.5
SCREEN_GLOW = (0.03, 0.05, 0.09)


def build(scene: bpy.types.Scene, thing: dict) -> None:
    frame = frame_of(scene, thing)
    top = steel_desk(frame)
    plastic = materials.black_plastic()
    models.bare(MONITOR, plastic)
    models.bare(KEYBOARD, plastic)
    models.stand(MONITOR, frame, 0.0, MONITOR_Y, top, scale=MONITOR_SCALE)
    models.stand(KEYBOARD, frame, 0.0, KEYBOARD_Y, top)
    display_y = MONITOR_Y - DISPLAY_FRONT * MONITOR_SCALE
    display_z = top + DISPLAY_CENTRE_HEIGHT * MONITOR_SCALE
    lit_display(frame, display_y - 0.001, display_z)
    note(frame, thing["sign"], display_y - 0.004, display_z)


def lit_display(frame: bpy.types.Object, y: float, z: float) -> None:
    """The login screen: a dim even glow, with nothing on it to read."""
    width, height = (side * MONITOR_SCALE for side in DISPLAY)
    shape = Shape("monitor display")
    shape.box((0.0, y, z), (width, 0.001, height), materials.plain("monitor display", (0.004, 0.005, 0.006), roughness=0.1,
                                                                   Emission_Color=(*SCREEN_GLOW, 1.0), Emission_Strength=1.0))
    shape.finish(frame, rounding=0.0)


def note(frame: bpy.types.Object, text: str, y: float, z: float) -> None:
    """The note on the glass, a little askew, with the text written across it."""
    width, height = NOTE
    shape = Shape("sticky note")
    shape.sheet((0.0, 0.0, 0.0), width, height, materials.paper("note paper", NOTE_YELLOW))
    paper = shape.finish(frame, rounding=0.0)
    paper.location = (0.0, y, z)
    paper.rotation_euler.y = math.radians(NOTE_TILT_DEGREES)
    lettering.write(text, TEXT_WIDTH * width, TEXT_HEIGHT * height, materials.plain("note ink", INK, roughness=0.5),
                    paper, (0.0, -0.0003, 0.0))
