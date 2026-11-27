"""
The three small devices that hang on walls, each under its sign: the control
terminal in the staff room, the network port and the emergency call button in
the hall. Each is built on the face of its own wall cell, the face the robot
uses it from.
"""

import bpy

from in_blender.warehouse.things import materials, signs
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE, frame_of
from in_blender.warehouse.things.shapes import Shape

WALL = -FACE                                    # y of the wall's face in the thing's frame; devices stand out towards -y
TERMINAL_SIGN_HEIGHT, PORT_SIGN_HEIGHT, ALARM_SIGN_HEIGHT = 1.27, 1.2, 1.2
TERMINAL_CENTRE, TERMINAL_CASE, TERMINAL_SCREEN = 0.9, (0.62, 0.065, 0.4), (0.52, 0.3)
SCREEN_GLOW = (0.012, 0.04, 0.065)
PORT_CENTRE, PORT_BOX, TRUNKING = 0.85, (0.088, 0.036, 0.088), (0.025, 0.016)
JACK = (0.017, 0.014)
BUTTON_CENTRE, BUTTON_BOX = 0.9, (0.12, 0.062, 0.12)
BUTTON_RADIUS = 0.03


def terminal(scene: bpy.types.Scene, thing: dict) -> None:
    """A flat screen in a steel case, idle and glowing faintly, with a pilot lamp."""
    frame = frame_of(scene, thing)
    signs.wall_sign("terminal", thing["sign"], frame, WALL, TERMINAL_SIGN_HEIGHT)
    width, depth, height = TERMINAL_CASE
    front = WALL - depth
    shape = Shape("terminal")
    shape.box((0.0, WALL - depth / 2, TERMINAL_CENTRE), TERMINAL_CASE,
              materials.painted_steel("terminal case", srgb(58, 62, 66)))
    shape.frame((0.0, front - 0.003, TERMINAL_CENTRE), TERMINAL_SCREEN[0] + 0.03, TERMINAL_SCREEN[1] + 0.03, 0.015, 0.006,
                materials.black_plastic())
    lamp_x, lamp_z = width / 2 - 0.03, TERMINAL_CENTRE - height / 2 + 0.022
    shape.bar((lamp_x, front, lamp_z), (lamp_x, front - 0.0015, lamp_z), 0.004,
              materials.lamp("terminal lamp", (0.05, 1.0, 0.15), 5.0), sides=12)
    shape.finish(frame, rounding=0.003)
    screen = Shape("terminal screen")
    glass = materials.plain("terminal screen", (0.004, 0.005, 0.006), roughness=0.08,
                            Emission_Color=(*SCREEN_GLOW, 1.0), Emission_Strength=1.0)
    screen.box((0.0, front - 0.001, TERMINAL_CENTRE), (TERMINAL_SCREEN[0], 0.002, TERMINAL_SCREEN[1]), glass)
    screen.finish(frame, rounding=0.0)


def port(scene: bpy.types.Scene, thing: dict) -> None:
    """A data socket in a surface box, fed through plastic trunking that comes up from the floor."""
    frame = frame_of(scene, thing)
    signs.wall_sign("port", thing["sign"], frame, WALL, PORT_SIGN_HEIGHT)
    white = materials.plastic("socket white", (0.62, 0.62, 0.58), roughness=0.35)
    width, depth, height = PORT_BOX
    front, bottom = WALL - depth, PORT_CENTRE - height / 2
    shape = Shape("network port")
    shape.box((0.0, WALL - depth / 2, PORT_CENTRE), PORT_BOX, white)
    shape.box((0.0, WALL - TRUNKING[1] / 2, bottom / 2), (TRUNKING[0], TRUNKING[1], bottom), white)
    jack_height = PORT_CENTRE - 0.004
    shape.box((0.0, front, jack_height), (JACK[0], 0.004, JACK[1]), materials.plain("socket hole", (0.004, 0.004, 0.004)))
    shape.box((0.0, front - 0.0005, jack_height + JACK[1] / 2 + 0.004), (0.006, 0.003, 0.004), white)
    for x in (-0.03, 0.03):
        shape.bar((x, front, PORT_CENTRE), (x, front - 0.001, PORT_CENTRE), 0.003, materials.zinc(), sides=8)
    shape.finish(frame, rounding=0.0025)


def alarm(scene: bpy.types.Scene, thing: dict) -> None:
    """A red call point with a large mushroom button."""
    frame = frame_of(scene, thing)
    signs.wall_sign("alarm", thing["sign"], frame, WALL, ALARM_SIGN_HEIGHT)
    depth = BUTTON_BOX[1]
    front = WALL - depth
    shape = Shape("call button")
    shape.box((0.0, WALL - depth / 2, BUTTON_CENTRE), BUTTON_BOX,
              materials.plastic("call point red", srgb(190, 22, 20), roughness=0.3))
    shape.bar((0.0, front, BUTTON_CENTRE), (0.0, front - 0.006, BUTTON_CENTRE), BUTTON_RADIUS + 0.012,
              materials.plastic("call point collar", (0.6, 0.6, 0.58)))
    shape.bar((0.0, front - 0.006, BUTTON_CENTRE), (0.0, front - 0.022, BUTTON_CENTRE), 0.018, materials.black_plastic())
    red = materials.plain("call button red", srgb(225, 16, 12), roughness=0.22)
    shape.bar((0.0, front - 0.02, BUTTON_CENTRE), (0.0, front - 0.034, BUTTON_CENTRE), BUTTON_RADIUS, red)
    shape.bar((0.0, front - 0.034, BUTTON_CENTRE), (0.0, front - 0.042, BUTTON_CENTRE), BUTTON_RADIUS, red,
              end_radius=0.6 * BUTTON_RADIUS)
    shape.finish(frame, rounding=0.003)
