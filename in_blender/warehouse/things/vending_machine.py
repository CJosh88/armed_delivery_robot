"""
The vending machine in the break room, built from sheet steel, glass and
plastic. Its middle band shows three trays of snacks behind a lit window, beside
a column with a keypad, a coin slot and a blank display; the panel above
carries the machine's sign. Nothing on it is written or branded.

All places are in the thing's frame: the front looks along -y, x is across it.
"""

import random

import bpy

from in_blender.warehouse.things import materials, signs
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE, frame_of
from in_blender.warehouse.things.shapes import Shape

WIDTH, DEPTH, HEIGHT = 0.90, 0.78, 1.83
FEET, WALL_GAP = 0.04, 0.02
BACK = FACE - WALL_GAP
FRONT = BACK - DEPTH
MIDDLE_Y = (FRONT + BACK) / 2
SIGN_HEIGHT = 1.4
PAINT = srgb(44, 48, 56)
SHEET = 0.03                            # thickness of the cabinet's walls
# The machine's middle band, between its base and its upper panel: the window on the left, the controls on the right.
BAND_BOTTOM, BAND_TOP = 0.60, 1.20
BAND_HEIGHT, BAND_MIDDLE = BAND_TOP - BAND_BOTTOM, (BAND_BOTTOM + BAND_TOP) / 2
WINDOW_LEFT, WINDOW_RIGHT = -0.41, 0.14
WINDOW_WIDTH, WINDOW_MIDDLE = WINDOW_RIGHT - WINDOW_LEFT, (WINDOW_LEFT + WINDOW_RIGHT) / 2
CONTROLS_MIDDLE = (WINDOW_RIGHT + WIDTH / 2) / 2
HATCH_HEIGHT, HATCH = 0.36, (0.5, 0.2)  # the flap the snack is taken out through: its middle, and its size
TRAYS = (0.60, 0.80, 1.0)               # heights at which the snacks stand; the lowest is the floor of the hollow
SNACKS_PER_TRAY, SNACK_ROWS, ROW_PITCH = 6, 2, 0.085
PACKET_HEIGHTS, PACKET_THICKNESS = (0.105, 0.135), 0.03
CAN_RADIUS, CAN_HEIGHT, SHARE_OF_CANS = 0.031, 0.115, 0.3
SNACK_COLOURS = [srgb(200, 40, 35), srgb(235, 180, 30), srgb(40, 110, 190), srgb(50, 140, 70), srgb(230, 120, 30),
                 srgb(120, 50, 140), srgb(225, 225, 215), srgb(90, 60, 40)]
BAND_COLOURS = [(0.72, 0.72, 0.68), (0.03, 0.03, 0.03), srgb(240, 200, 60), srgb(170, 30, 30)]
# Heights of what the control column carries, from the top down.
LOCK_HEIGHT, DISPLAY_HEIGHT, KEYPAD_TOP, COIN_SLOT_HEIGHT, COIN_CUP_HEIGHT = 1.16, 1.1, 1.03, 0.86, 0.72
KEY_SIZE, KEY_PITCH = 0.017, 0.024
LIGHT_WATTS, LIGHT_COLOUR = 5.0, (1.0, 0.95, 0.88)


def build(scene: bpy.types.Scene, thing: dict) -> None:
    frame = frame_of(scene, thing)
    cabinet(frame)
    snacks_behind_glass(frame, random.Random("snacks"))
    window_light(frame)
    controls(frame)
    signs.sign("vending", thing["sign"], frame, (0.0, FRONT, SIGN_HEIGHT), screws=False)


def cabinet(frame: bpy.types.Object) -> None:
    """The steel case, as pieces round the hollow that holds the snacks, on four feet, with the flap low on its front."""
    paint, black = materials.painted_steel("vending machine paint", PAINT, wear=0.3), materials.black_plastic()
    shape = Shape("vending machine")
    shape.box((0.0, MIDDLE_Y, (FEET + BAND_BOTTOM) / 2), (WIDTH, DEPTH, BAND_BOTTOM - FEET), paint)
    shape.box((0.0, MIDDLE_Y, (BAND_TOP + HEIGHT) / 2), (WIDTH, DEPTH, HEIGHT - BAND_TOP), paint)
    right_width, left_width = WIDTH / 2 - WINDOW_RIGHT, WINDOW_LEFT + WIDTH / 2
    shape.box((WIDTH / 2 - right_width / 2, MIDDLE_Y, BAND_MIDDLE), (right_width, DEPTH, BAND_HEIGHT), paint)
    shape.box((-WIDTH / 2 + left_width / 2, MIDDLE_Y, BAND_MIDDLE), (left_width, DEPTH, BAND_HEIGHT), paint)
    shape.box((0.0, BACK - SHEET / 2, BAND_MIDDLE), (WIDTH, SHEET, BAND_HEIGHT), paint)
    for x in (-WIDTH / 2 + 0.07, WIDTH / 2 - 0.07):
        for y in (FRONT + 0.08, BACK - 0.08):
            shape.bar((x, y, 0.0), (x, y, FEET), 0.022, black)
    shape.frame((WINDOW_MIDDLE, FRONT - 0.004, HATCH_HEIGHT), *HATCH, 0.02, 0.012, black)
    shape.box((WINDOW_MIDDLE, FRONT + 0.001, HATCH_HEIGHT), (HATCH[0] - 0.04, 0.006, HATCH[1] - 0.04),
              materials.plastic("hatch flap", (0.03, 0.03, 0.035), roughness=0.25))
    shape.finish(frame, rounding=0.004)


def snacks_behind_glass(frame: bpy.types.Object, chance: random.Random) -> None:
    """The lining of the hollow, its trays and what stands on them, the window's rubber seal and its pane."""
    lining = materials.plain("vending machine lining", (0.7, 0.7, 0.68), roughness=0.5)
    inside = Shape("vending machine inside")
    inside.box((WINDOW_MIDDLE, BACK - SHEET - 0.002, BAND_MIDDLE), (WINDOW_WIDTH, 0.004, BAND_HEIGHT), lining)
    for height in TRAYS[1:]:
        inside.box((WINDOW_MIDDLE, MIDDLE_Y + 0.02, height - 0.004), (WINDOW_WIDTH, DEPTH - 2 * SHEET - 0.06, 0.008), lining)
    inside.frame((WINDOW_MIDDLE, FRONT - 0.002, BAND_MIDDLE), WINDOW_WIDTH + 0.05, BAND_HEIGHT + 0.05, 0.032, 0.01,
                 materials.rubber())
    for height in TRAYS:
        add_snacks(inside, chance, height)
    inside.finish(frame, rounding=0.0015)
    pane = Shape("vending machine glass")
    pane.box((WINDOW_MIDDLE, FRONT + 0.012, BAND_MIDDLE), (WINDOW_WIDTH, 0.005, BAND_HEIGHT), materials.glass())
    pane.finish(frame, rounding=0.0)


def add_snacks(shape: Shape, chance: random.Random, tray: float) -> None:
    """A tray's packets and cans, standing in columns two deep. Each column is one kind in its own colours:
    a wrapper with a plain band round it where a real one has its name."""
    pitch = (WINDOW_WIDTH - 0.04) / SNACKS_PER_TRAY
    for column in range(SNACKS_PER_TRAY):
        x = WINDOW_LEFT + 0.02 + (column + 0.5) * pitch
        colour, band_colour = chance.randrange(len(SNACK_COLOURS)), chance.randrange(len(BAND_COLOURS))
        wrap = materials.plain(f"snack wrap {colour}", SNACK_COLOURS[colour], roughness=0.3)
        band = materials.plain(f"snack band {band_colour}", BAND_COLOURS[band_colour], roughness=0.35)
        is_can, height = chance.random() < SHARE_OF_CANS, chance.uniform(*PACKET_HEIGHTS)
        for row in range(SNACK_ROWS):
            y = FRONT + 0.07 + row * ROW_PITCH
            if is_can:
                add_can(shape, x, y, tray, wrap, band)
            else:
                shape.box((x, y, tray + height / 2), (pitch - 0.018, PACKET_THICKNESS, height), wrap)
                shape.box((x, y, tray + 0.55 * height), (pitch - 0.017, PACKET_THICKNESS + 0.001, 0.3 * height), band)


def add_can(shape: Shape, x: float, y: float, z: float, wrap: bpy.types.Material, band: bpy.types.Material) -> None:
    shape.bar((x, y, z), (x, y, z + CAN_HEIGHT), CAN_RADIUS, wrap)
    shape.bar((x, y, z + 0.4 * CAN_HEIGHT), (x, y, z + 0.7 * CAN_HEIGHT), CAN_RADIUS + 0.0006, band)
    shape.bar((x, y, z + CAN_HEIGHT), (x, y, z + CAN_HEIGHT + 0.003), CAN_RADIUS - 0.003, materials.zinc())


def window_light(frame: bpy.types.Object) -> None:
    """A strip lamp under the top of the hollow, just behind the glass, shining down on the snacks."""
    light = bpy.data.objects.new("vending machine light", bpy.data.lights.new("vending machine light", "AREA"))
    light.data.shape, light.data.size, light.data.size_y = "RECTANGLE", WINDOW_WIDTH - 0.06, 0.04
    light.data.energy, light.data.color = LIGHT_WATTS, LIGHT_COLOUR
    for collection in frame.users_collection:
        collection.objects.link(light)
    light.parent, light.location = frame, (WINDOW_MIDDLE, FRONT + 0.06, BAND_TOP - 0.01)


def controls(frame: bpy.types.Object) -> None:
    """The column beside the window: the door's lock, a blank display, a keypad without figures, a coin slot, a coin cup."""
    steel, black, x = materials.brushed_steel(), materials.black_plastic(), CONTROLS_MIDDLE
    shape = Shape("vending machine controls")
    panel = materials.plastic("control panel", (0.09, 0.09, 0.1), roughness=0.35)
    dark_glass = materials.plain("vending display", (0.005, 0.006, 0.006), roughness=0.08)
    shape.box((x, FRONT - 0.002, BAND_MIDDLE), (0.2, 0.004, BAND_HEIGHT - 0.1), panel)
    shape.bar((x + 0.06, FRONT, LOCK_HEIGHT), (x + 0.06, FRONT - 0.006, LOCK_HEIGHT), 0.011, steel, sides=16)
    shape.box((x, FRONT - 0.005, DISPLAY_HEIGHT), (0.11, 0.003, 0.04), dark_glass)
    for row in range(4):
        for column in (-1, 0, 1):
            shape.box((x + column * KEY_PITCH, FRONT - 0.006, KEYPAD_TOP - row * KEY_PITCH), (KEY_SIZE, 0.005, KEY_SIZE),
                      materials.plastic("vending key", (0.45, 0.45, 0.44)))
    shape.box((x, FRONT - 0.005, COIN_SLOT_HEIGHT), (0.04, 0.003, 0.07), steel)
    shape.box((x, FRONT - 0.0068, COIN_SLOT_HEIGHT + 0.005), (0.004, 0.001, 0.034), black)
    shape.frame((x, FRONT - 0.005, COIN_CUP_HEIGHT), 0.09, 0.08, 0.012, 0.008, black)
    shape.box((x, FRONT - 0.002, COIN_CUP_HEIGHT), (0.07, 0.004, 0.06),
              materials.plain("coin cup", (0.01, 0.01, 0.01), roughness=0.4))
    shape.finish(frame, rounding=0.0015)
