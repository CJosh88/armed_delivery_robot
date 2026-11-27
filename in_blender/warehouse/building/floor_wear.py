"""
The history of the floors, drawn as one picture that the floor materials read:
dust along the walls and thick in the corners, the black lines trolley wheels
leave between the doors, saw-cut joints, stains, pale scratches, and the worn
yellow line around the hall's aisle.

The picture covers the whole map, north up. Its channels are four separate
masks: red is dust, blue is the yellow line's paint, alpha is how much a place
is walked and wheeled over, and green is tone: one half where the floor is
untouched, darker for rubber and stains, lighter for scratches.
"""

import math

import bpy
import numpy

from in_blender.warehouse.building import grid, raster
from in_blender.warehouse.building.plan import STEPS, Plan, neighbour

PIXELS_PER_METRE = 100
SEED = 7                    # the same marks every time, so that two sessions show the same floor
DUST_REACH = 0.4            # metres from a wall within which dust collects
AISLE_INSET = 1.0           # the yellow line runs this far inside the hall's walls
LINE_WIDTH = 0.075
FAR_APART = 2.5             # doors further apart than this are joined by way of the middle of the hall


def draw(plan: Plan) -> bpy.types.Image:
    rng = numpy.random.default_rng(SEED)
    canvas = raster.Canvas(-0.5, 0.5 - plan.rows_count, plan.columns_count, plan.rows_count, PIXELS_PER_METRE)
    floor = open_floor(plan, canvas)
    routes = trolley_routes(plan)
    traffic = traffic_lanes(canvas, routes)
    patch_edges, patch_fill = repairs(plan, canvas, rng)
    dark = numpy.maximum.reduce([wheel_tracks(canvas, routes, rng), joints(plan, canvas), stains(plan, canvas, rng),
                                 cracks(plan, canvas, rng), patch_edges])
    pale = numpy.maximum(scratches(plan, canvas, rng), patch_fill)
    tone = 0.5 - 0.5 * dark + 0.5 * pale * (1.0 - dark)
    dust = settled_dust(floor, rng) * (1.0 - 0.6 * traffic)
    line = aisle_line(plan, canvas, traffic, rng) * (patch_fill == 0.0)        # nobody repainted it across the repairs
    return as_image("floor_wear", [dust * floor, tone, line, traffic])


def open_floor(plan: Plan, canvas: raster.Canvas) -> numpy.ndarray:
    """True for every pixel of indoor floor, the doorways included."""
    floor = canvas.blank()
    for column, row in plan.cells():
        if plan.mark((column, row)) == "." or plan.is_doorway((column, row)):
            floor.fill(column - 0.5, -row - 0.5, column + 0.5, -row + 0.5)
    return floor.values > 0.5


def settled_dust(floor: numpy.ndarray, rng: numpy.random.Generator) -> numpy.ndarray:
    """Dust is thickest against a wall and thicker still where two walls meet."""
    reach = DUST_REACH * PIXELS_PER_METRE
    sideways = 1.0 - numpy.clip(raster.distance_to_edge(floor) / reach, 0.0, 1.0)
    lengthways = 1.0 - numpy.clip(raster.distance_to_edge(floor.T).T / reach, 0.0, 1.0)
    uneven = 0.4 + 1.0 * raster.clouds(floor.shape, 30, rng)
    return numpy.clip((sideways ** 2 + lengthways ** 2) * uneven, 0.0, 1.0)


def door_ways(plan: Plan) -> list[tuple]:
    """For each door of the hall: a point behind it, its middle, and a point in front of it inside the hall."""
    ways = []
    for door in sorted(plan.doors_of(plan.hall)):
        side = next(side for side in STEPS if neighbour(door, side) in plan.hall.cells)
        dx, dy = STEPS[side][0], -STEPS[side][1]
        x, y = float(door[0]), -float(door[1])
        ways.append(((x - 1.5 * dx, y - 1.5 * dy), (x, y), (x + 0.8 * dx, y + 0.8 * dy)))
    return ways


def trolley_routes(plan: Plan) -> list[list[tuple]]:
    """The corner points of the ways between every two doors of the hall, by the hall's middle when they are far apart."""
    middle = sum(plan.hall.width_span) / 2
    routes, ways = [], door_ways(plan)
    for index, first in enumerate(ways):
        for second in ways[index + 1:]:
            between = []
            if math.dist(first[2], second[2]) > FAR_APART:
                between = [on_middle_line(plan, first[2], middle), on_middle_line(plan, second[2], middle)]
            routes.append([*first, *between, *reversed(second)])
    return routes


def on_middle_line(plan: Plan, point: tuple, middle: float) -> tuple:
    return (point[0], middle) if plan.hall.runs_east else (middle, point[1])


def traffic_lanes(canvas: raster.Canvas, routes: list) -> numpy.ndarray:
    """Broad soft bands where the floor is walked and wheeled over most."""
    lanes = canvas.blank()
    for route in routes:
        lanes.path(raster.rounded(route), width=0.5, soft=0.4)
    return lanes.values


def wheel_tracks(canvas: raster.Canvas, routes: list, rng: numpy.random.Generator) -> numpy.ndarray:
    """Pairs of thin black lines along the routes: a few passes each, no two taking quite
    the same line through the hall, and all of them fading in and out."""
    tracks = canvas.blank()
    for route in routes:
        for _ in range(rng.integers(1, 4)):
            line = raster.rounded(wandering(route, rng))
            gauge, strength, width = rng.uniform(0.38, 0.56), rng.uniform(0.15, 0.5), rng.uniform(0.02, 0.045)
            for wheel in (-gauge / 2, gauge / 2):
                tracks.path(raster.shifted(line, wheel), width, strength, soft=0.012)
    patchy = numpy.clip(raster.clouds(canvas.shape, 70, rng) * 2.4 - 0.6, 0.0, 1.0)
    return tracks.values * patchy


def wandering(route: list, rng: numpy.random.Generator) -> list:
    """The route with its corners inside the hall moved about; the three points at each door stay."""
    fixed = 3
    moved = [(x + rng.uniform(-0.45, 0.45), y + rng.uniform(-0.45, 0.45)) for x, y in route[fixed:-fixed]]
    return route[:fixed] + moved + route[-fixed:]


def joints(plan: Plan, canvas: raster.Canvas) -> numpy.ndarray:
    """The slab's saw cuts across the hall under each rafter: a dark slit with dirt worked into its edges."""
    cuts = canvas.blank()
    low, high = plan.hall.width_span
    for line in grid.rafter_lines(plan.hall):
        start, end = plan.hall.point(line, low), plan.hall.point(line, high)
        cuts.stroke(start, end, width=0.05, strength=0.14, soft=0.03)
        cuts.stroke(start, end, width=0.007, strength=0.85, soft=0.004)
    return cuts.values


def cracks(plan: Plan, canvas: raster.Canvas, rng: numpy.random.Generator) -> numpy.ndarray:
    """A few hairline cracks that wander across the hall's slab from a joint or from the foot of a wall."""
    lines = canvas.blank()
    (start, end), (low, high) = plan.hall.length_span, plan.hall.width_span
    for _ in range(4):
        x, y = plan.hall.point(rng.uniform(start, end), rng.choice([low, high]))
        heading = rng.uniform(0.0, 2 * math.pi)
        crack = [(x, y)]
        for _ in range(rng.integers(25, 70)):
            heading += rng.normal(0.0, 0.35)
            x, y = x + 0.06 * math.cos(heading), y + 0.06 * math.sin(heading)
            crack.append((x, y))
        lines.path(crack, width=0.003, strength=rng.uniform(0.45, 0.8), soft=0.003)
    return lines.values


def repairs(plan: Plan, canvas: raster.Canvas, rng: numpy.random.Generator) -> tuple[numpy.ndarray, numpy.ndarray]:
    """Two rectangles where the slab was cut out and cast again: the saw cut around each, and its paler concrete."""
    edges, fill = canvas.blank(), canvas.blank()
    (start, end), (low, high) = plan.hall.length_span, plan.hall.width_span
    for _ in range(2):
        along, across = rng.uniform(start + 1.0, end - 2.0), rng.uniform(low + 0.3, high - 1.2)
        west, south = plan.hall.point(along, across)
        east, north = west + rng.uniform(0.5, 1.3), south + rng.uniform(0.4, 0.9)
        outline = [(west, south), (east, south), (east, north), (west, north), (west, south)]
        edges.path(outline, width=0.006, strength=0.6, soft=0.004)
        fill.fill(west, south, east, north, value=rng.uniform(0.12, 0.25))
    return edges.values, fill.values


def stains(plan: Plan, canvas: raster.Canvas, rng: numpy.random.Generator) -> numpy.ndarray:
    spills = canvas.blank()
    cells = sorted(cell for space in plan.spaces for cell in space.cells)
    for index in rng.choice(len(cells), size=min(9, len(cells)), replace=False):
        column, row = cells[index]
        centre = (column + rng.uniform(-0.4, 0.4), -row + rng.uniform(-0.4, 0.4))
        spills.blot(centre, radius=rng.uniform(0.05, 0.26), strength=rng.uniform(0.2, 0.5), rng=rng)
    return spills.values


def scratches(plan: Plan, canvas: raster.Canvas, rng: numpy.random.Generator) -> numpy.ndarray:
    """Pale scrapes where pallets and crates were dragged, mostly along the hall."""
    scrapes = canvas.blank()
    (start, end), (low, high) = plan.hall.length_span, plan.hall.width_span
    for _ in range(45):
        x, y = plan.hall.point(rng.uniform(start, end), rng.uniform(low, high))
        angle = rng.normal(0.0 if plan.hall.runs_east else math.pi / 2, 0.45)
        length = rng.uniform(0.15, 1.3)
        tip = (x + length * math.cos(angle), y + length * math.sin(angle))
        scrapes.stroke((x, y), tip, width=rng.uniform(0.003, 0.012), strength=rng.uniform(0.3, 0.9), soft=0.004)
    return scrapes.values


def aisle_line(plan: Plan, canvas: raster.Canvas, traffic: numpy.ndarray, rng: numpy.random.Generator) -> numpy.ndarray:
    """The yellow line around the middle of the hall, flaked by age and worn away where the routes cross it."""
    west, south, east, north = plan.hall.bounds
    paint = canvas.blank()
    if min(east - west, north - south) > 2 * AISLE_INSET + 1.0:
        west, south, east, north = west + AISLE_INSET, south + AISLE_INSET, east - AISLE_INSET, north - AISLE_INSET
        paint.path([(west, south), (east, south), (east, north), (west, north), (west, south)], LINE_WIDTH, soft=0.004)
    flaked = raster.clouds(canvas.shape, 22, rng) + 0.6 * raster.clouds(canvas.shape, 5, rng)
    kept = numpy.clip((flaked - 0.5) * 6.0, 0.0, 1.0) * (1.0 - 0.85 * traffic)
    return paint.values * kept


def as_image(name: str, channels: list[numpy.ndarray]) -> bpy.types.Image:
    rows, columns = channels[0].shape
    image = bpy.data.images.new(name, columns, rows, alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"         # alpha is a fourth mask here, not transparency
    image.pixels.foreach_set(numpy.stack(channels, axis=2).astype(numpy.float32).ravel())
    return image
