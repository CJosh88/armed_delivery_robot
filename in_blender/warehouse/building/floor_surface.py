"""
The floors' material: scanned concrete, sealed, with dust lying on it and the
marks drawn by floor_wear.py on top. A room's floor can carry a worn coat of
floor paint over the same concrete.
"""

import bpy

from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import add_grime_overlay, material_from_maps, repaint, scale_roughness
from in_blender.asset_import.node_graph import Graph
from in_blender.warehouse.building.plan import Plan

CONCRETE_TILE_M = 3.0       # the size of one copy of the scanned concrete, from its catalogue entry
DUST_TILE_M = 2.3           # the dust map repeats at another size, so that the two never line up
SEALED = 0.45               # how much of the scan's roughness the sealed floor keeps
CONCRETE = (0.15, 0.147, 0.14)
DUST = (0.34, 0.31, 0.27)
RUBBER = (0.02, 0.02, 0.02)
SCRAPED = (0.42, 0.41, 0.39)
LINE_YELLOW = (0.62, 0.42, 0.03)


def floor(name: str, plan: Plan, wear: bpy.types.Image, paint: tuple | None = None) -> bpy.types.Material:
    """The floor of one space. wear is the picture from floor_wear.draw; paint is the colour of a coat of floor paint."""
    material = material_from_maps(asset_folder("concrete_floor_worn_001"), name, CONCRETE_TILE_M)
    repaint(material, CONCRETE)
    scale_roughness(material, SEALED)
    dust_map = next(asset_folder("SurfaceImperfections014").glob("*_Opacity.jpg"))
    add_grime_overlay(material, dust_map, DUST_TILE_M, roughness_gain=0.45, colour=DUST, colour_amount=0.35)
    graph = Graph(material)
    on_map = graph.placed(graph.position(), scale=(1 / plan.columns_count, 1 / plan.rows_count, 1.0),
                          shift=(0.5 / plan.columns_count, 1.0 - 0.5 / plan.rows_count, 0.0))
    marks, traffic = graph.picture(wear, on_map, repeat=False)
    add_patches(graph)
    if paint:
        add_floor_paint(graph, paint, traffic)
    add_wear(graph, marks)
    return material


def add_patches(graph: Graph) -> None:
    """Broad lighter and darker areas, so that the scan's three-metre repeat does not show along the hall."""
    cloud = graph.noise(graph.position(), scale=0.55, detail=3.0)
    graph.set("Base Color", graph.scaled(graph.current("Base Color"), graph.math("MULTIPLY_ADD", cloud, 0.7, 0.65)))


def add_floor_paint(graph: Graph, paint: tuple, traffic) -> None:
    """A coat of floor paint, worn through to the concrete where people walk and chipped in small flakes elsewhere."""
    chips = graph.noise(graph.position(), scale=14.0, detail=6.0, roughness=0.75)
    walked = graph.math("MULTIPLY_ADD", traffic, 0.45, graph.math("MULTIPLY", chips, 0.6))
    coat = graph.below(walked, 0.4, 0.62)
    graph.set("Base Color", graph.mix(coat, graph.current("Base Color"), paint))
    graph.set("Roughness", graph.blend(coat, graph.current("Roughness"), 0.42))


def add_wear(graph: Graph, marks) -> None:
    """Lays the marks of the wear picture over the floor: the yellow line first, then what lies on top of it."""
    dust, tone, line = graph.channels(marks)
    dark = graph.math("MULTIPLY_ADD", tone, -2.0, 1.0, clamp=True)
    pale = graph.math("MULTIPLY_ADD", tone, 2.0, -1.0, clamp=True)
    colour, roughness = graph.current("Base Color"), graph.current("Roughness")
    colour, roughness = graph.mix(line, colour, LINE_YELLOW), graph.blend(line, roughness, 0.5)
    colour, roughness = graph.mix(dark, colour, RUBBER), graph.blend(dark, roughness, 0.65)
    colour = graph.mix(graph.math("MULTIPLY", pale, 0.6), colour, SCRAPED)
    colour = graph.mix(graph.math("MULTIPLY", dust, 0.75), colour, DUST)
    roughness = graph.math("MULTIPLY_ADD", dust, 0.5, roughness, clamp=True)
    graph.set("Base Color", colour)
    graph.set("Roughness", roughness)
