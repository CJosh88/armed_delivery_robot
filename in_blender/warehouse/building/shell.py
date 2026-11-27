"""
The shell of the building: the floor of every space and doorway, the walls with
a passage cut through each wall cell that holds a door, the lintel over each
passage, a threshold strip under each door, and the plinth or skirting along
the foot of the walls.
"""

import bpy

from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import OUTDOORS, Doorway, Plan, Space, WallFace
from in_blender.warehouse.building.sizes import (BELOW_FLOOR, OPENING_HEIGHT, PLINTH_DEPTH, PLINTH_HEIGHT,
                                                 SKIRTING_DEPTH, SKIRTING_HEIGHT)
from in_blender.warehouse.building.surfaces import Surfaces
from in_blender.warehouse.measures import DOOR_SET_BACK, DOOR_WIDTH

WALL_BEVEL = 0.005
# The floor finish changes under the closed door: this far in from the wall face the door is used from.
LEAF_LINE = DOOR_SET_BACK + 0.02
THRESHOLD_WIDTH, THRESHOLD_HEIGHT = 0.09, 0.005


def build(plan: Plan, surfaces: Surfaces) -> None:
    build_floors(plan, surfaces)
    build_walls(plan, surfaces)
    build_wall_feet(plan, surfaces)
    build_thresholds(plan, surfaces)


def build_floors(plan: Plan, surfaces: Surfaces) -> None:
    floors = {space.number: Parts() for space in plan.spaces}
    for space in plan.spaces:
        for column, row in space.cells:
            floors[space.number].level(column - 0.5, -row - 0.5, column + 0.5, -row + 0.5, 0.0)
    for doorway in plan.doorways():
        add_doorway_floor(plan, doorway, floors)
    for number, parts in floors.items():
        parts.build(f"floor_{number}", surfaces.floors[number])


def under_door(doorway: Doorway) -> tuple[float, float]:
    """The point of a passage's floor under the middle of its closed door."""
    (x, y), (out_x, out_y) = doorway.centre, doorway.outward
    reach = 0.5 - LEAF_LINE
    return x + out_x * reach, y + out_y * reach


def add_doorway_floor(plan: Plan, doorway: Doorway, floors: dict) -> None:
    """The floor of a passage in two strips that meet under the door: each side's own finish runs up to it."""
    (x, y), (out_x, out_y) = doorway.centre, doorway.outward
    line = under_door(doorway)
    for side_cell, far_edge in ((doorway.in_front, 0.5), (doorway.behind, -0.5)):
        edge = (x + out_x * far_edge, y + out_y * far_edge)
        across = (abs(out_y) / 2, abs(out_x) / 2)
        west, east = sorted((line[0], edge[0]))
        south, north = sorted((line[1], edge[1]))
        strip = floors[floor_number(plan, side_cell)]
        strip.level(west - across[0], south - across[1], east + across[0], north + across[1], 0.0)


def floor_number(plan: Plan, cell: tuple) -> int:
    """Whose floor finish a strip of doorway next to a cell gets; next to the street it is the hall's concrete."""
    seen_from = plan.looks_into(cell)
    return seen_from.number if isinstance(seen_from, Space) else plan.hall.number


def wall_material(plan: Plan, surfaces: Surfaces, front: tuple) -> bpy.types.Material:
    """The finish of a wall face by the cell it looks into. The sides of a passage are
    finished like the room behind its door."""
    seen_from = plan.looks_into(front)
    if seen_from == OUTDOORS:
        return surfaces.outer_wall
    if isinstance(seen_from, Space):
        return surfaces.walls[seen_from.number]
    doorway = next(doorway for doorway in plan.doorways() if doorway.cell == front)
    return wall_material(plan, surfaces, doorway.behind)


def build_walls(plan: Plan, surfaces: Surfaces) -> None:
    by_material = {}
    for face in plan.wall_faces():
        add_wall_face(by_material.setdefault(wall_material(plan, surfaces, face.front), Parts()), face)
    for doorway in plan.doorways():
        add_soffit(by_material.setdefault(wall_material(plan, surfaces, doorway.cell), Parts()), doorway)
    for material, parts in by_material.items():
        parts.build(f"walls_{material.name}", material, bevel_m=WALL_BEVEL)


def add_wall_face(parts: Parts, face: WallFace) -> None:
    (x0, y0), (x1, y1) = face.ends
    low = face.low - BELOW_FLOOR if face.low == 0.0 else face.low
    parts.face((x1, y1, low), (x0, y0, low), (x0, y0, face.high), (x1, y1, face.high))


def add_soffit(parts: Parts, doorway: Doorway) -> None:
    """The underside of the lintel over a passage."""
    x, y = doorway.centre
    parts.level(x - 0.5, y - 0.5, x + 0.5, y + 0.5, OPENING_HEIGHT, faces_up=False)


def build_wall_feet(plan: Plan, surfaces: Surfaces) -> None:
    """A dark painted upstand along the hall's walls, a skirting board in the rooms."""
    plinth, skirting = Parts(), Parts()
    for space in plan.spaces:
        for face in plan.faces_around(space):
            if space.is_hall:
                add_foot(plinth, face, PLINTH_HEIGHT, PLINTH_DEPTH)
            else:
                add_foot(skirting, face, SKIRTING_HEIGHT, SKIRTING_DEPTH)
    plinth.build("plinth", surfaces.plinth, bevel_m=0.003)
    skirting.build("skirting", surfaces.skirting, bevel_m=0.002)


def add_foot(parts: Parts, face: WallFace, height: float, depth: float) -> None:
    (x0, y0), (x1, y1) = face.ends
    outline = [(-0.01, -0.01), (depth, -0.01), (depth, height - depth / 2), (depth / 2, height), (-0.01, height)]
    parts.profile(outline, (x0, y0, 0.0), (x1, y1, 0.0))


def build_thresholds(plan: Plan, surfaces: Surfaces) -> None:
    """A low metal strip on the floor under each closed door, covering the joint between the two floor finishes."""
    strips = Parts()
    half_width, top = THRESHOLD_WIDTH / 2, THRESHOLD_HEIGHT
    outline = [(-half_width, 0.0), (half_width, 0.0), (half_width - 0.012, top), (-half_width + 0.012, top)]
    for doorway in plan.doorways():
        (x, y), (out_x, out_y) = under_door(doorway), doorway.outward
        half = DOOR_WIDTH / 2
        strips.profile(outline, (x + out_y * half, y - out_x * half, 0.0), (x - out_y * half, y + out_x * half, 0.0))
    strips.build("thresholds", surfaces.threshold)
