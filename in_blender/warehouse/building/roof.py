"""
The hall's roof seen from below: steel rafters across the hall, purlins along it
on top of them, the profiled deck on top of those, and in every second bay a
strip of translucent sheet with the daylight behind it.
"""

import bpy

from in_blender.asset_import.node_graph import Graph
from in_blender.warehouse.building import grid
from in_blender.warehouse.building import surfaces as surface_kinds
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import Plan, Space
from in_blender.warehouse.building.sizes import DECK_HEIGHT, PURLIN_DEPTH, RAFTER_DEPTH
from in_blender.warehouse.building.surfaces import Surfaces
from in_blender.warehouse.measures import HALL_CEILING

BEARING = 0.3               # how far rafters, purlins and deck run on over the walls around the hall
RAFTER_FLANGE, RAFTER_PLATE, RAFTER_WEB = 0.11, 0.012, 0.008
PURLIN_SPACING = 1.0        # aimed at; the hall's width is divided evenly
PURLIN_FLANGE, PURLIN_SHEET = 0.055, 0.004
ROOFLIGHT_WIDTH = 0.95
ROOFLIGHT_INTO_BAY = 0.28   # where in its bay a rooflight lies, as a fraction of the bay: clear of the lamp in the middle
DAYLIGHT = (0.72, 0.85, 1.0)
DAYLIGHT_STRENGTH = 0.95    # how bright the sky looks through the dirty sheet, about half of the open sky


def build(plan: Plan, surfaces: Surfaces) -> None:
    hall = plan.hall
    build_rafters(hall, surfaces)
    build_purlins(hall, surfaces)
    build_deck(hall)
    build_rooflights(hall)


def i_section(depth: float, flange: float, plate: float, web: float) -> list[tuple[float, float]]:
    """The outline of a steel beam shaped like an I, its underside on the bar's own line."""
    half, thin = flange / 2, web / 2
    return [(-half, 0.0), (half, 0.0), (half, plate), (thin, plate), (thin, depth - plate), (half, depth - plate),
            (half, depth), (-half, depth), (-half, depth - plate), (-thin, depth - plate), (-thin, plate), (-half, plate)]


def channel(depth: float, flange: float, sheet: float) -> list[tuple[float, float]]:
    """The outline of a cold-rolled purlin: a C standing on its lower flange, open to one side."""
    return [(0.0, 0.0), (flange, 0.0), (flange, sheet), (sheet, sheet), (sheet, depth - sheet), (flange, depth - sheet),
            (flange, depth), (0.0, depth)]


def build_rafters(hall: Space, surfaces: Surfaces) -> None:
    low, high = hall.width_span
    rafters = Parts()
    outline = i_section(RAFTER_DEPTH, RAFTER_FLANGE, RAFTER_PLATE, RAFTER_WEB)
    for line in grid.rafter_lines(hall):
        rafters.profile(outline, hall.at(line, low - BEARING, HALL_CEILING), hall.at(line, high + BEARING, HALL_CEILING))
    rafters.build("rafters", surfaces.steel_paint, bevel_m=0.002)


def purlin_lines(hall: Space) -> list[float]:
    """Where the purlins run, as positions across the hall's width."""
    low, high = hall.width_span
    count = max(2, round((high - low) / PURLIN_SPACING))
    return [low + (high - low) * (number + 0.5) / count for number in range(count)]


def build_purlins(hall: Space, surfaces: Surfaces) -> None:
    start, end = hall.length_span
    purlins = Parts()
    outline = channel(PURLIN_DEPTH, PURLIN_FLANGE, PURLIN_SHEET)
    height = HALL_CEILING + RAFTER_DEPTH
    for line in purlin_lines(hall):
        purlins.profile(outline, hall.at(start - BEARING, line, height), hall.at(end + BEARING, line, height))
    purlins.build("purlins", surfaces.galvanised)


def sheet(hall: Space, along: tuple[float, float], across: tuple[float, float], height: float) -> Parts:
    """A level sheet over part of the hall, looking down."""
    (west, south), (east, north) = hall.point(along[0], across[0]), hall.point(along[1], across[1])
    parts = Parts()
    parts.level(west, south, east, north, height, faces_up=False)
    return parts


def ribs_across(item: bpy.types.Object, hall: Space) -> None:
    """Turns the sheet's texture so that its ribs run across the hall, from purlin to purlin."""
    if not hall.runs_east:
        for loop in item.data.uv_layers.active.data:
            loop.uv = (loop.uv[1], loop.uv[0])


def build_deck(hall: Space) -> None:
    (start, end), (low, high) = hall.length_span, hall.width_span
    deck = sheet(hall, (start - BEARING, end + BEARING), (low - BEARING, high + BEARING), DECK_HEIGHT)
    ribs_across(deck.build("roof_deck", surface_kinds.roof_deck()), hall)


def rooflight_starts(hall: Space) -> list[float]:
    """Every second bay has a rooflight, beginning with the second bay."""
    edges = grid.bay_edges(hall)
    bays = list(zip(edges, edges[1:]))[1::2]
    return [first + (second - first) * ROOFLIGHT_INTO_BAY - ROOFLIGHT_WIDTH / 2 for first, second in bays]


def build_rooflights(hall: Space) -> None:
    low, high = hall.width_span
    material = rooflight_material()
    for number, start in enumerate(rooflight_starts(hall)):
        light = sheet(hall, (start, start + ROOFLIGHT_WIDTH), (low, high), DECK_HEIGHT - 0.003)
        ribs_across(light.build(f"rooflight_{number}", material), hall)


def rooflight_material() -> bpy.types.Material:
    """Translucent sheet with the sky behind it: it glows, less where moss and dirt lie on top of it."""
    material = surface_kinds.roof_deck()
    material.name = "rooflight"
    graph = Graph(material)
    dirt = graph.noise(graph.placed(graph.uv(), scale=(5.0, 0.5, 1.0)), scale=1.0, detail=4.0, roughness=0.7)
    clear = graph.math("MULTIPLY_ADD", graph.above(dirt, 0.3, 0.75), 0.45, 0.55)
    ribbed = graph.math("DIVIDE", graph.brightness(graph.current("Base Color")), 0.5)
    glow = graph.scaled(graph.scaled(DAYLIGHT, clear), ribbed)
    graph.set("Emission Color", glow)
    graph.set("Emission Strength", DAYLIGHT_STRENGTH)
    graph.set("Base Color", (0.3, 0.32, 0.3))
    return material
