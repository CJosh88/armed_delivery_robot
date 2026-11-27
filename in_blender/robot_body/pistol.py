"""
The gun: a service pistol of ordinary size, clamped by the rail under its barrel
onto the mount, with a solenoid beside the trigger guard to pull the trigger.

It is built in the gun's own frame, which the mount tilts and pans: the barrel
points along x, and the muzzle is at measures.GUN_MUZZLE. Everything below is
placed from the muzzle, so x runs back from 0. The slide is a part of its own,
so that it can run back when the gun fires.
"""

import math

import bmesh
import bpy
from mathutils import Matrix

from in_blender.robot_body.materials import ALUMINIUM, ANODISED, PLASTIC, RUBBER, STEEL
from in_blender.robot_body.measures import GUN_MUZZLE, GUN_TURNTABLE
from in_blender.robot_body.shapes import ALONG_X, UPRIGHT, at, beam, finish, screw, sideways, turned

MUZZLE = at(*GUN_MUZZLE)
SLIDE_LENGTH, SLIDE_WIDTH, SLIDE_HEIGHT = 0.186, 0.026, 0.024
SLIDE_ABOVE_BORE = 0.003                    # the slide's middle line, above the barrel's
BARREL_RADIUS, BORE_RADIUS = 0.0072, 0.0046
FRAME_BELOW_BORE, FRAME_WIDTH, FRAME_HEIGHT = 0.020, 0.028, 0.024
GRIP_TOP = (-0.152, -0.028)                 # where the grip leaves the frame: along the barrel, and below it
GRIP_RAKE_DEGREES = 108.0                   # from the barrel's line round to the grip's: straight down, and 18 more to the back
GRIP_LENGTH, GRIP_WIDTH, GRIP_DEPTH = 0.090, 0.030, 0.050
RAIL = (-0.058, -0.012)                     # the stretch of the frame under the barrel that the clamp holds
SOLENOID_STARTS = -0.112                    # the back end of the solenoid's housing, beside the trigger guard


def frame(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    """All of the gun that stays where it is when the slide runs back, and the clamp that holds it."""
    bm = bmesh.new()
    turned(bm, MUZZLE @ ALONG_X, [(-0.11, BARREL_RADIUS), (0.003, BARREL_RADIUS), (0.003, BORE_RADIUS), (-0.03, BORE_RADIUS)],
           ANODISED, around=20)
    beam(bm, MUZZLE @ at(0.0, 0.0, -FRAME_BELOW_BORE), [(-0.184, FRAME_WIDTH, FRAME_HEIGHT, 0.004),
                                                        (-0.016, FRAME_WIDTH, FRAME_HEIGHT, 0.004),
                                                        (-0.010, FRAME_WIDTH - 0.004, FRAME_HEIGHT - 0.006, 0.004)], PLASTIC)
    grip(bm)
    trigger_guard(bm)
    clamp(bm)
    return finish(bm, "gun_frame", scene, parent)


def grip(bm: bmesh.types.BMesh) -> None:
    """The grip with the magazine's floor plate at its foot."""
    place = MUZZLE @ at(GRIP_TOP[0], 0.0, GRIP_TOP[1]) @ Matrix.Rotation(math.radians(GRIP_RAKE_DEGREES), 4, "Y")
    beam(bm, place, [(0.0, GRIP_WIDTH, GRIP_DEPTH, 0.011), (GRIP_LENGTH, GRIP_WIDTH, GRIP_DEPTH - 0.002, 0.011)], PLASTIC)
    beam(bm, place, [(GRIP_LENGTH - 0.002, GRIP_WIDTH + 0.002, GRIP_DEPTH + 0.004, 0.009),
                     (GRIP_LENGTH + 0.008, GRIP_WIDTH + 0.002, GRIP_DEPTH + 0.004, 0.009)], PLASTIC)


def trigger_guard(bm: bmesh.types.BMesh) -> None:
    beam(bm, MUZZLE @ at(-0.144, 0.0, -0.066), [(0.0, 0.012, 0.006, 0.002), (0.084, 0.012, 0.006, 0.002)], PLASTIC)
    beam(bm, MUZZLE @ at(-0.063, 0.0, -0.068) @ UPRIGHT, [(0.0, 0.012, 0.006, 0.002), (0.04, 0.012, 0.006, 0.002)], PLASTIC)
    trigger = MUZZLE @ at(-0.098, 0.0, -0.030) @ Matrix.Rotation(math.radians(100.0), 4, "Y")
    beam(bm, trigger, [(0.0, 0.006, 0.007, 0.002), (0.024, 0.006, 0.005, 0.002)], STEEL)


def clamp(bm: bmesh.types.BMesh) -> None:
    """Two jaws screwed together round the rail, standing on the mount's turntable, and the solenoid
    that reaches back to the trigger."""
    rail_bottom = GUN_MUZZLE[2] - FRAME_BELOW_BORE - FRAME_HEIGHT / 2
    start, end = GUN_MUZZLE[0] + RAIL[0], GUN_MUZZLE[0] + RAIL[1]
    height = rail_bottom + 0.012 - GUN_TURNTABLE
    beam(bm, at(0.0, 0.0, GUN_TURNTABLE + height / 2), [(start, FRAME_WIDTH + 0.02, height, 0.004),
                                                       (end, FRAME_WIDTH + 0.02, height, 0.004)], ALUMINIUM)
    for side in (1.0, -1.0):
        for along in (start + 0.01, end - 0.01):
            screw(bm, at(along, side * (FRAME_WIDTH / 2 + 0.01), GUN_TURNTABLE + height / 2) @ sideways(side), radius=0.004)
    solenoid = MUZZLE @ at(SOLENOID_STARTS, FRAME_WIDTH / 2 + 0.012, -0.048)
    as_far_as_the_clamp = RAIL[0] - SOLENOID_STARTS + 0.002
    beam(bm, solenoid, [(0.0, 0.02, 0.022, 0.004), (as_far_as_the_clamp, 0.02, 0.022, 0.004)], ANODISED)
    # Its rubber-tipped finger, inside the trigger guard in front of the trigger.
    beam(bm, solenoid @ at(0.018, -0.012, 0.0), [(0.0, 0.016, 0.006, 0.002), (0.008, 0.016, 0.006, 0.002)], RUBBER)


def slide(scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    """The slide with its two sights, and the bright barrel showing through the port the cases fly out of."""
    bm = bmesh.new()
    middle = MUZZLE @ at(0.0, 0.0, SLIDE_ABOVE_BORE)
    beam(bm, middle, [(-SLIDE_LENGTH, SLIDE_WIDTH, SLIDE_HEIGHT, 0.005), (-0.005, SLIDE_WIDTH, SLIDE_HEIGHT, 0.005),
                      (0.0, SLIDE_WIDTH - 0.004, SLIDE_HEIGHT - 0.004, 0.004)], ANODISED)
    top = middle @ at(0.0, 0.0, SLIDE_HEIGHT / 2)
    beam(bm, top @ at(-0.016, 0.0, 0.001), [(0.0, 0.004, 0.005, 0.001), (0.008, 0.004, 0.005, 0.001)], PLASTIC)
    for side in (1.0, -1.0):
        beam(bm, top @ at(-SLIDE_LENGTH + 0.006, side * 0.006, 0.001), [(0.0, 0.006, 0.006, 0.001), (0.009, 0.006, 0.006, 0.001)],
             PLASTIC)
    beam(bm, top @ at(-0.108, -0.006, -0.0005), [(0.0, 0.015, 0.002, 0.0008), (0.042, 0.015, 0.002, 0.0008)], STEEL)
    return finish(bm, "gun_slide", scene, parent)
