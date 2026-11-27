"""
The suspended ceilings of the rooms: mineral fibre tiles in a grid that starts
in each room's south-west corner, so that whole tiles meet two of its walls.
"""

import math

import bpy

from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import material_from_maps
from in_blender.asset_import.node_graph import Graph
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import Plan, Space
from in_blender.warehouse.building.sizes import INTO_WALL
from in_blender.warehouse.building.surfaces import Surfaces
from in_blender.warehouse.measures import ROOM_CEILING

TILE = 0.6
TILES_PER_PICTURE = 6       # the scanned ceiling shows six tiles each way
STAIN = (0.35, 0.24, 0.1)


def build(plan: Plan, surfaces: Surfaces) -> None:
    material = tiles_material()
    for room in plan.rooms:
        west, south, east, north = room.bounds
        tiles = Parts()
        tiles.level(west - INTO_WALL, south - INTO_WALL, east + INTO_WALL, north + INTO_WALL, ROOM_CEILING, faces_up=False)
        start_grid_at(tiles.build(f"ceiling_{room.number}", material), west, south)


def start_grid_at(item: bpy.types.Object, west: float, south: float) -> None:
    """Moves the texture so that a tile joint lies on the room's west and south walls."""
    for loop in item.data.uv_layers.active.data:
        loop.uv = (loop.uv[0] - west, loop.uv[1] - south)


def tile_around(room: Space, point: tuple[float, float]) -> tuple[float, float, float, float]:
    """West, south, east and north edge of the ceiling tile over a point of the room."""
    west, south, _, _ = room.bounds
    column, row = math.floor((point[0] - west) / TILE), math.floor((point[1] - south) / TILE)
    return west + column * TILE, south + row * TILE, west + (column + 1) * TILE, south + (row + 1) * TILE


def tiles_material() -> bpy.types.Material:
    """Scanned ceiling tiles, greyed by age, with the brown rings of an old leak here and there."""
    material = material_from_maps(asset_folder("OfficeCeiling001"), "ceiling_tiles", TILE * TILES_PER_PICTURE,
                                  leave_out=("emission", "metallic"))
    graph = Graph(material)
    aged = graph.scaled(graph.current("Base Color"), (0.62, 0.61, 0.57))
    damp = graph.noise(graph.position(), scale=0.9, detail=3.0, roughness=0.6)
    ring = graph.within(damp, 0.72, 0.74, edge=0.05)
    patch = graph.math("MULTIPLY", graph.above(damp, 0.7, 0.78), 0.35)
    stained = graph.math("MAXIMUM", graph.math("MULTIPLY", ring, 0.6), patch)
    graph.set("Base Color", graph.mix(stained, aged, STAIN))
    return material
