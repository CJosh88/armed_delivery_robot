"""
What a camera catches of a bullet hitting someone two metres away: for a few
frames a small red haze where it went in, thrown back towards the gun, and a
larger, thinner one beyond the body, thrown the way the shot went. Nothing
spurts. Both have thinned away in a third of a second.

They are drawn as the gun's smoke is (robot_body/gun_smoke.py), and hang in
the air where the hit was while the body falls away from them.
"""

import math

import bpy
from mathutils import Vector

from in_blender.robot_body import gun_smoke
from in_blender.robot_body.gun_gas import thickness, thin_out
from in_blender.robot_body.materials import Recipe

LASTS = 0.3                         # seconds from the hit until the last of it has thinned away
# Each haze: metres it is thrown, metres it spreads to (its radius), and how much of what is behind it
# it hides at first, in the middle of it.
TOWARDS_GUN, BEYOND = (0.09, 0.085, 0.7), (0.22, 0.13, 0.5)
THROUGH_THE_BODY = 0.28             # metres from where the shot went in to where the haze beyond starts
FIRST_RADIUS = 0.02
SLOWS_IN, SPREADS_IN = 0.05, 0.10   # seconds in which a haze has made 63 % of its way, and of its spreading
SINKS = 0.5                         # metres a second
COLOUR = (0.55, 0.07, 0.06)         # drops too fine to see one by one: far paler than blood that has gathered
SOFTNESS, RAGGED, GRAIN = 1.8, (0.3, 1.3), 2.2          # see gun_gas.thickness; the grain is per haze, not per metre


class Mist:
    def __init__(self, scene: bpy.types.Scene):
        material = fine_blood()
        self.hazes = [gun_smoke.puff(scene, number, material, "blood_mist") for number in range(2)]
        for item in self.hazes:
            item.hide_render = True

    def show(self, since_hit: float, went_in: Vector, shot_went: Vector) -> None:
        """The mist that many seconds after a hit: where the shot went into the body, as a point of
        the scene, and the way it flew, level and one long. None before the hit, nor once it has
        thinned away."""
        gone = not 0.0 <= since_hit < LASTS
        thrown_from = ((went_in, -shot_went, TOWARDS_GUN), (went_in + shot_went * THROUGH_THE_BODY, shot_went, BEYOND))
        for item, (start, way, (thrown, spreads_to, thickest)) in zip(self.hazes, thrown_from):
            item.hide_render = gone
            if gone:
                continue
            radius = FIRST_RADIUS + (spreads_to - FIRST_RADIUS) * (1.0 - math.exp(-since_hit / SPREADS_IN))
            item.location = start + way * thrown * (1.0 - math.exp(-since_hit / SLOWS_IN)) - Vector((0.0, 0.0, SINKS * since_hit))
            item.scale = (radius, radius, radius)
            # The material reads how thin the haze has become from the fourth number of its object's colour.
            item.color[3] = thickest * (1.0 - since_hit / LASTS)

    def key(self, frame: int) -> None:
        for item in self.hazes:
            item.keyframe_insert("hide_render", frame=frame)
            item.keyframe_insert("location", frame=frame)
            item.keyframe_insert("scale", frame=frame)
            item.keyframe_insert("color", index=3, frame=frame)


def fine_blood() -> bpy.types.Material:
    """Red, lit evenly from above whichever way the shell's face points, and thinning as it spreads."""
    recipe = Recipe("blood mist", COLOUR, 1.0)
    recipe.set(recipe.surface, {"Normal": recipe.add("ShaderNodeCombineXYZ", {"Z": 1.0}).outputs["Vector"]})
    spread = recipe.add("ShaderNodeObjectInfo").outputs["Alpha"]
    thick = recipe.combined("MULTIPLY", thickness(recipe, SOFTNESS, RAGGED, GRAIN), spread)
    thin_out(recipe, recipe.surface.outputs["BSDF"], thick)
    return recipe.material
