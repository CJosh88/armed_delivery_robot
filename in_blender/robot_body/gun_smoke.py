"""
The powder smoke a shot leaves: a few thin grey puffs that the gas throws
forward from the muzzle. They slow down at once, spread, drift up a little and
are gone within a second.

The puffs hang in the air, not on the gun: they are placed in the robot's
frame, and the robot stands still for as long as they last.
"""

import math

import bmesh
import bpy

from in_blender.robot_body.gun_gas import cloud, thickness, thin_out
from in_blender.robot_body.materials import Recipe
from in_blender.robot_body.shapes import UNTURNED, turned

LASTS = 0.8                         # seconds from the shot until the last of it has thinned away
# Each puff: metres it is thrown forward, metres it spreads to (its radius), and metres a second it rises.
PUFFS = [(0.10, 0.07, 0.10), (0.24, 0.10, 0.06), (0.40, 0.12, 0.03)]
STARTS_AHEAD, FIRST_RADIUS = 0.03, 0.025
SLOWS_IN, SPREADS_IN = 0.12, 0.30   # seconds in which a puff has made 63 % of its way, and of its spreading
THICKEST = 0.40                     # how much of what is behind a puff it hides at first, in the middle of it
GREY = (0.62, 0.61, 0.6)
SOFTNESS, RAGGED, GRAIN = 3.0, (0.3, 1.3), 1.8          # see gun_gas.thickness; the grain is per puff, not per metre
ROUND = 10                          # faces from pole to pole of a puff


class Smoke:
    def __init__(self, scene: bpy.types.Scene, robot_base: bpy.types.Object):
        material = smoke()
        self.puffs = [puff(scene, number, material) for number in range(len(PUFFS))]
        for item in self.puffs:
            item.parent = robot_base
            item.hide_render = True

    def show(self, since_shot: float, muzzle: tuple, along: tuple) -> None:
        """The smoke that many seconds after a shot left the muzzle, a point of the robot's frame,
        along that direction. There is none before the shot, nor in the instant of it, which is
        all fire, nor once it has thinned away."""
        gone = not 0.0 < since_shot < LASTS
        for item, (thrown, spreads_to, rises) in zip(self.puffs, PUFFS):
            item.hide_render = gone
            if gone:
                continue
            ahead = STARTS_AHEAD + thrown * (1.0 - math.exp(-since_shot / SLOWS_IN))
            item.location = (muzzle[0] + ahead * along[0], muzzle[1] + ahead * along[1],
                             muzzle[2] + ahead * along[2] + rises * since_shot)
            radius = FIRST_RADIUS + (spreads_to - FIRST_RADIUS) * (1.0 - math.exp(-since_shot / SPREADS_IN))
            item.scale = (radius, radius, radius)
            # The material reads how thin the puff has become from the fourth number of its object's colour.
            item.color[3] = THICKEST * (1.0 - since_shot / LASTS)

    def key(self, frame: int) -> None:
        for item in self.puffs:
            item.keyframe_insert("hide_render", frame=frame)
            item.keyframe_insert("location", frame=frame)
            item.keyframe_insert("scale", frame=frame)
            item.keyframe_insert("color", index=3, frame=frame)


def puff(scene: bpy.types.Scene, number: int, material: bpy.types.Material, name: str = "gun_smoke") -> bpy.types.Object:
    """A ball one metre in radius, to be scaled down to the puff's size."""
    bm = bmesh.new()
    turns = [math.pi * step / ROUND for step in range(1, ROUND)]
    outline = [(-1.0, 0.0)] + [(-math.cos(turn), math.sin(turn)) for turn in turns] + [(1.0, 0.0)]
    turned(bm, UNTURNED, outline, 0, around=2 * ROUND)
    item = cloud(bm, f"{name}_{number}", material, scene)
    item.rotation_euler = (1.3 * number, 2.1 * number, 0.0)     # so that no two puffs show the same patches
    return item


def smoke() -> bpy.types.Material:
    """Pale grey, lit evenly from above whichever way the shell's face points, and thinning as its puff spreads."""
    recipe = Recipe("gun smoke", GREY, 1.0)
    recipe.set(recipe.surface, {"Normal": recipe.add("ShaderNodeCombineXYZ", {"Z": 1.0}).outputs["Vector"]})
    spread = recipe.add("ShaderNodeObjectInfo").outputs["Alpha"]
    thick = recipe.combined("MULTIPLY", thickness(recipe, SOFTNESS, RAGGED, GRAIN), spread)
    thin_out(recipe, recipe.surface.outputs["BSDF"], thick)
    return recipe.material
