"""
World light for Blender 4.5.

    set_world_hdri(path)      an equirectangular HDRI as light and backdrop
    set_world_colour(...)     a plain evenly lit world, for judging materials
"""

import math
from pathlib import Path

import bpy


def fresh_world_nodes():
    world = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    world.node_tree.nodes.clear()
    return world.node_tree.nodes, world.node_tree.links


def set_world_hdri(path: Path, strength: float = 1.0, turn_degrees: float = 0.0,
                   tint: tuple[float, float, float] = (1.0, 1.0, 1.0)) -> None:
    """Light the scene with an HDRI, turned about the vertical axis. tint multiplies its
    colour, to take a cast out of a sky (a bluish dusk sky wants about (1.3, 1.0, 0.7)).
    Blender reads .hdr and .exr as Linear Rec.709 by itself, which is what Poly Haven and
    ambientCG HDRIs are."""
    nodes, links = fresh_world_nodes()
    coordinates = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0, 0, math.radians(turn_degrees))
    picture = nodes.new("ShaderNodeTexEnvironment")
    picture.image = bpy.data.images.load(str(path), check_existing=True)
    balance = nodes.new("ShaderNodeVectorMath")
    balance.operation = "MULTIPLY"
    balance.inputs[1].default_value = tint
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = strength
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(coordinates.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], picture.inputs["Vector"])
    links.new(picture.outputs["Color"], balance.inputs[0])
    links.new(balance.outputs["Vector"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])


def set_world_colour(colour: tuple[float, float, float] = (1.0, 1.0, 1.0), strength: float = 1.0) -> None:
    nodes, links = fresh_world_nodes()
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (*colour, 1.0)
    background.inputs["Strength"].default_value = strength
    links.new(background.outputs["Background"], nodes.new("ShaderNodeOutputWorld").inputs["Surface"])
