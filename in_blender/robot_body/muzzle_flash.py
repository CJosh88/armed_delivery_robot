"""
The flash at the muzzle when the gun fires. Burning powder gas is there for a
few thousandths of a second, so a camera catches it in one frame and no more.

It is two things: a ball of fire with a few tongues, which is what the camera
sees, and a lamp in the middle of it, which for that one frame lights the gun,
the floor and whoever stands near. The fire itself lights nothing (gun_gas.py);
the lamp does that for it, without the noise a small bright surface makes.
"""

import math

import bmesh
import bpy
from mathutils import Matrix

from in_blender.robot_body.gun_gas import cloud, thickness, thin_out
from in_blender.robot_body.materials import Recipe
from in_blender.robot_body.measures import GUN_MUZZLE
from in_blender.robot_body.shapes import ALONG_X, at, turned

# The fire's outline as (distance from the muzzle, radius): a ball that the gas blows forward.
BALL = [(0.0, 0.0), (0.012, 0.022), (0.05, 0.05), (0.10, 0.058), (0.16, 0.04), (0.21, 0.0)]
TONGUE = [(0.0, 0.0), (0.02, 0.02), (0.06, 0.032), (0.10, 0.03), (0.125, 0.017), (0.132, 0.0)]
# Each tongue: degrees it leans out from the barrel's line, degrees round that line, and its size.
TONGUES = [(34.0, 20.0, 1.0), (58.0, 150.0, 0.65), (24.0, 265.0, 1.25), (70.0, 80.0, 0.45)]
CORE, RIM = (1.0, 0.86, 0.6), (1.0, 0.3, 0.05)
# The fire's emission in its thin outskirts and in the thick of it, where the scene's white is 1. The
# thick of it is far beyond what the camera's sensor holds, and its lens spreads that into a glow.
RIM_STRENGTH, CORE_STRENGTH = 3.0, 200.0
SOFTNESS, RAGGED, GRAIN = 3.0, (0.25, 1.5), 28.0        # see gun_gas.thickness
LAMP_AHEAD = 0.07                   # metres in front of the muzzle
LAMP_WATTS, LAMP_COLOUR, LAMP_RADIUS = 80.0, (1.0, 0.72, 0.42), 0.04
# No two flashes are alike: each is turned about the barrel's line by this much more than the one before.
TURN_PER_SHOT_DEGREES = 137.0


class MuzzleFlash:
    def __init__(self, scene: bpy.types.Scene, gun: bpy.types.Object):
        self.fire, self.lamp = fire(scene), lamp(scene)
        for item, ahead in ((self.fire, 0.0), (self.lamp, LAMP_AHEAD)):
            item.parent = gun
            item.location = (GUN_MUZZLE[0] + ahead, GUN_MUZZLE[1], GUN_MUZZLE[2])
        self.show(None)

    def show(self, shot_number: int | None) -> None:
        """The flash of the gun's shot of that number, or no flash for None."""
        for item in (self.fire, self.lamp):
            item.hide_render = shot_number is None
        self.fire.rotation_euler.x = math.radians(TURN_PER_SHOT_DEGREES) * (shot_number or 0)

    def key(self, frame: int) -> None:
        for item in (self.fire, self.lamp):
            item.keyframe_insert("hide_render", frame=frame)
        self.fire.keyframe_insert("rotation_euler", index=0, frame=frame)


def fire(scene: bpy.types.Scene) -> bpy.types.Object:
    bm = bmesh.new()
    turned(bm, ALONG_X, BALL, 0, around=24)
    for lean, around, size in TONGUES:
        leaning = Matrix.Rotation(math.radians(around), 4, "X") @ Matrix.Rotation(math.radians(-lean), 4, "Y")
        turned(bm, at(0.01, 0.0, 0.0) @ leaning @ Matrix.Scale(size, 4) @ ALONG_X, TONGUE, 0, around=12)
    return cloud(bm, "muzzle_flash", burning_gas(), scene)


def burning_gas() -> bpy.types.Material:
    """Nearly white in the thick of the fire, red in its outskirts."""
    recipe = Recipe("muzzle flash", CORE, 0.5)
    thick = thickness(recipe, SOFTNESS, RAGGED, GRAIN)
    glow = recipe.add("ShaderNodeEmission", {"Color": recipe.mixed(thick, RIM, CORE),
                                             "Strength": recipe.between(thick, RIM_STRENGTH, CORE_STRENGTH)})
    thin_out(recipe, glow.outputs["Emission"], thick)
    return recipe.material


def lamp(scene: bpy.types.Scene) -> bpy.types.Object:
    light = bpy.data.lights.new("muzzle_flash_lamp", "POINT")
    light.energy, light.color, light.shadow_soft_size = LAMP_WATTS, LAMP_COLOUR, LAMP_RADIUS
    item = bpy.data.objects.new("muzzle_flash_lamp", light)
    scene.collection.objects.link(item)
    return item
