"""
The part of the warehouse that never changes, built from the layout's map:

    plan.py                 the map read as walls, doorways, the hall, the rooms and the street
    grid.py                 the hall's structural grid, which roof, lamps and floor joints share
    sizes.py                the measurements these files agree on
    meshes.py               boxes, tubes and profiles collected into objects, and joined at the end
    surfaces.py             the materials; floor_surface.py and wall_surface.py make the worn floors
                            and walls, floor_wear.py (with raster.py) draws the floors' marks
    shell.py                floors, walls with their doorways, plinths, thresholds
    roof.py                 the hall's rafters, purlins, deck and rooflights
    ceilings.py             the rooms' suspended ceilings
    outside.py              pavement, road, the street side of the walls, the sky
    lighting.py             light fittings and the light they give
    services.py             cable tray, conduit, duct and sprinkler pipe under the hall's roof
    dressing.py             the small things on the hall's walls and floor; spots.py finds room for them
    room_fittings.py        radiators and air grilles in the rooms
"""

import bpy

from in_blender.warehouse.building import (ceilings, dressing, lighting, outside, roof, room_fittings, services,
                                           shell)
from in_blender.warehouse.building.meshes import join_parts
from in_blender.warehouse.building.plan import Plan
from in_blender.warehouse.building.surfaces import Surfaces


def build(scene: bpy.types.Scene, layout: dict) -> None:
    """Builds everything into the scene, which has to be Blender's current one."""
    plan = Plan(layout)
    surfaces = Surfaces(plan)
    for part in (shell, roof, ceilings, outside, lighting, services, dressing, room_fittings):
        part.build(plan, surfaces)
    join_parts("building")
