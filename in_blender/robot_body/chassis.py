"""
The base the robot drives on: a low painted box with a rubber bumper round its
foot, a guard over the driven wheel on each side (wheels.py) and a caster under
each end. On it is what a machine working in a warehouse carries: an emergency
stop, a lid over the batteries, a window for its distance sensor, a lamp that
shows it is on.
"""

import bmesh
import bpy

from in_blender.robot_body.materials import ALUMINIUM, GLASS, LAMP, PAINT, PLASTIC, RED, RUBBER, STEEL, YELLOW
from in_blender.robot_body.measures import (BASE_CENTRE_AHEAD, BASE_HEIGHT, BASE_LENGTH, BASE_WIDTH, GROUND_CLEARANCE,
                                            WHEEL_ASIDE, WHEEL_RADIUS, WHEEL_WIDTH)
from in_blender.robot_body.shapes import (ACROSS, ALONG_X, ALONG_Y, BACK_ALONG_X, UPRIGHT, at, beam, cover_plate, finish, screw,
                                          turned)

CORNER = 0.06
BUMPER_TOP = 0.095
FRONT, BACK = BASE_CENTRE_AHEAD + BASE_LENGTH / 2, BASE_CENTRE_AHEAD - BASE_LENGTH / 2
CASTER_RADIUS = 0.032


def build(scene: bpy.types.Scene, parent: bpy.types.Object) -> None:
    bm = bmesh.new()
    box(bm)
    for side in (1.0, -1.0):
        wheel_guard(bm, side)
    for end in (FRONT - 0.09, BACK + 0.09):
        turned(bm, at(end, 0.0, CASTER_RADIUS) @ ALONG_Y, [(-0.014, CASTER_RADIUS), (0.014, CASTER_RADIUS)], RUBBER)
    deck(bm)
    front_face(bm)
    back_and_sides(bm)
    finish(bm, "robot_base_shell", scene, parent)


def box(bm: bmesh.types.BMesh) -> None:
    """Belly, bumper and painted shell, each a slice of the same rounded outline one above the other."""
    place = at(BASE_CENTRE_AHEAD, 0.0, 0.0) @ UPRIGHT
    width, length, top = BASE_WIDTH, BASE_LENGTH, BASE_HEIGHT
    beam(bm, place, [(GROUND_CLEARANCE, width - 0.04, length - 0.06, CORNER - 0.01),
                     (0.05, width - 0.02, length - 0.03, CORNER - 0.005)], PLASTIC)
    beam(bm, place, [(0.045, width - 0.004, length - 0.004, CORNER), (0.053, width + 0.012, length + 0.012, CORNER + 0.006),
                     (BUMPER_TOP - 0.008, width + 0.012, length + 0.012, CORNER + 0.006),
                     (BUMPER_TOP, width - 0.004, length - 0.004, CORNER)], RUBBER)
    beam(bm, place, [(BUMPER_TOP - 0.01, width, length, CORNER), (top - 0.02, width, length, CORNER),
                     (top - 0.006, width - 0.012, length - 0.012, CORNER - 0.006),
                     (top, width - 0.04, length - 0.04, CORNER - 0.02)], PAINT)


def wheel_guard(bm: bmesh.types.BMesh, side: float) -> None:
    """The guard over the driven wheel on the left (side 1) or the right (side -1). The wheels are in wheels.py."""
    beam(bm, at(-0.13, side * WHEEL_ASIDE, 2 * WHEEL_RADIUS + 0.016), [(0.0, WHEEL_WIDTH + 0.02, 0.014, 0.006),
                                                                      (0.26, WHEEL_WIDTH + 0.02, 0.014, 0.006)], PAINT)


def deck(bm: bmesh.types.BMesh) -> None:
    cover_plate(bm, at(FRONT - 0.15, 0.0, BASE_HEIGHT - 0.002), length=0.2, width=0.26)
    stop = at(BACK + 0.09, 0.12, BASE_HEIGHT)
    turned(bm, stop, [(0.0, 0.032), (0.01, 0.032), (0.01, 0.015), (0.022, 0.015)], YELLOW)
    turned(bm, stop, [(0.02, 0.015), (0.02, 0.024), (0.03, 0.024), (0.037, 0.017), (0.037, 0.0)], RED)
    for across in (-0.03, 0.03):        # the two contacts it charges through, at the back
        beam(bm, at(BACK - 0.002, across, 0.17) @ ALONG_X, [(-0.02, 0.02, 0.006, 0.002), (0.02, 0.02, 0.006, 0.002)], STEEL)


def front_face(bm: bmesh.types.BMesh) -> None:
    """The dark window of the distance sensor and, above it, the lamp."""
    beam(bm, at(FRONT - 0.001, -0.15, 0.155) @ ACROSS, [(0.0, 0.008, 0.04, 0.003), (0.30, 0.008, 0.04, 0.003)], GLASS)
    beam(bm, at(FRONT - 0.001, -0.07, 0.212) @ ACROSS, [(0.0, 0.005, 0.008, 0.002), (0.14, 0.005, 0.008, 0.002)], LAMP)
    for across in (-0.17, 0.17):
        screw(bm, at(FRONT, across, 0.155) @ ALONG_X, radius=0.004)


def back_and_sides(bm: bmesh.types.BMesh) -> None:
    """Slots that let the air out on each side, and the maker's plate riveted to the back."""
    for side in (1.0, -1.0):
        for slot in range(6):
            beam(bm, at(BACK + 0.07 + 0.012 * slot, side * BASE_WIDTH / 2, 0.135) @ UPRIGHT,
                 [(0.0, 0.004, 0.007, 0.001), (0.07, 0.004, 0.007, 0.001)], PLASTIC)
    beam(bm, at(BACK - 0.0005, -0.1, 0.2), [(-0.001, 0.07, 0.04, 0.003), (0.001, 0.07, 0.04, 0.003)], ALUMINIUM)
    for across in (-0.03, 0.03):
        for up in (-0.015, 0.015):
            screw(bm, at(BACK - 0.0015, -0.1 + across, 0.2 + up) @ BACK_ALONG_X, radius=0.002)
