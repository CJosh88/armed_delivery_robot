"""
What the muzzle flash and the powder smoke are both drawn as. Gas has no
surface, and a true volume costs far more samples than a frame here gets. So a
cloud is a closed shell that is solid where the camera looks through the thick
of it and thins out to nothing towards its outline, unevenly, as gas does.

Such a shell is seen by the camera only: it throws no shadow and lights nothing.
"""

import bmesh
import bpy

from in_blender.robot_body.materials import Recipe


def cloud(bm: bmesh.types.BMesh, name: str, material: bpy.types.Material, scene: bpy.types.Scene) -> bpy.types.Object:
    """The mesh as an object of the scene, made of that one material."""
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    item = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(item)
    item.visible_diffuse = item.visible_glossy = item.visible_transmission = item.visible_shadow = False
    return item


def thickness(recipe: Recipe, softness: float, ragged: tuple, grain: float):
    """How much gas the camera looks through at each point of a shell, 0 to 1: most in the middle,
    none at the outline. softness says how gradually it thins out; ragged is the range of shares
    between which it varies from place to place, in patches `grain` to the metre."""
    outline = recipe.add("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    even = recipe.combined("POWER", recipe.combined("SUBTRACT", 1.0, outline), softness)
    return recipe.combined("MULTIPLY", even, recipe.between(recipe.noise(grain, 2.0), *ragged, of=(0.3, 0.7)))


def thin_out(recipe: Recipe, shader, thick) -> None:
    """Makes the recipe's material that shader where the gas is thick, and lets the scene through where it is thin."""
    nothing = recipe.add("ShaderNodeBsdfTransparent").outputs["BSDF"]
    gas = recipe.add("ShaderNodeMixShader", {"Fac": thick, 1: nothing, 2: shader})
    recipe.set(recipe.nodes["Material Output"], {"Surface": gas.outputs["Shader"]})
