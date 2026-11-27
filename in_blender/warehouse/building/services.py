"""
What runs under the hall's roof: a cable tray along one wall, the conduit that
feeds the lamps, conduit along the top of the other wall, a ventilation duct
and a sprinkler main, each hung the way a fitter would hang it. All of it is
above head height.
"""

from in_blender.warehouse.building import grid
from in_blender.warehouse.building.lighting import BATTEN_DROP, BATTEN_TOP, batten_rows
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import Plan, Space
from in_blender.warehouse.building.sizes import HEAD_ROOM, RAFTER_DEPTH
from in_blender.warehouse.building.surfaces import Surfaces
from in_blender.warehouse.measures import HALL_CEILING

TRAY_HEIGHT, TRAY_WIDTH, TRAY_DEPTH, TRAY_OFF_WALL = 3.27, 0.2, 0.05, 0.03
BRACKET_SPACING = 1.2
# Each cable in the tray: how far across the tray it lies, and its radius.
CABLES = [(0.03, 0.009), (0.055, 0.007), (0.085, 0.012), (0.115, 0.008), (0.14, 0.008), (0.165, 0.011)]
CONDUIT_RADIUS = 0.011
WALL_CONDUIT_HEIGHT = 3.32
DUCT_RADIUS, DUCT_FROM_WALL = 0.16, 0.75
DUCT_REACH = 0.72           # the duct ends this far along the hall, as a fraction of its length
DUCT_JOINT_EVERY = 1.5
PIPE_RADIUS, PIPE_FROM_TRAY_WALL = 0.03, 1.1
PURLIN_UNDERSIDE = HALL_CEILING + RAFTER_DEPTH
LOWEST = min(TRAY_HEIGHT - 0.03, HALL_CEILING - 0.06 - 2 * DUCT_RADIUS)       # the tray's brackets, the duct's hangers
assert LOWEST >= HEAD_ROOM, "what hangs under the roof must leave head room over every cell"


def build(plan: Plan, surfaces: Surfaces) -> None:
    hall = plan.hall
    low, high = hall.width_span
    doors_high = sum(1 for doorway in plan.doorways() if across_of(hall, doorway.centre) > high)
    doors_low = sum(1 for doorway in plan.doorways() if across_of(hall, doorway.centre) < low)
    # The tray follows the wall with more doors in it, where most of what needs cables is; the duct keeps to the other.
    tray_side = 1 if doors_high >= doors_low else -1
    tray_wall = high if tray_side > 0 else low
    duct_wall = low if tray_side > 0 else high
    build_cable_tray(hall, tray_wall, tray_side, surfaces)
    build_lamp_conduit(hall, tray_wall, tray_side, surfaces)
    build_duct(hall, duct_wall + tray_side * DUCT_FROM_WALL, surfaces)
    build_wall_conduit(hall, duct_wall, -tray_side, surfaces)
    build_sprinkler_main(hall, tray_wall - tray_side * PIPE_FROM_TRAY_WALL, surfaces)


def across_of(hall: Space, point: tuple[float, float]) -> float:
    return point[1] if hall.runs_east else point[0]


def build_cable_tray(hall: Space, wall: float, side: int, surfaces: Surfaces) -> None:
    """A galvanised tray on brackets along the wall, with a handful of cables lying in it."""
    start, end = hall.length_span
    near, far = wall - side * TRAY_OFF_WALL, wall - side * (TRAY_OFF_WALL + TRAY_WIDTH)
    middle = (near + far) / 2
    half, lip, sheet = TRAY_WIDTH / 2, TRAY_DEPTH, 0.003
    outline = [(-half, 0.0), (half, 0.0), (half, lip), (half - sheet, lip), (half - sheet, sheet),
               (-half + sheet, sheet), (-half + sheet, lip), (-half, lip)]
    tray, cables = Parts(), Parts()
    tray.profile(outline, hall.at(start, middle, TRAY_HEIGHT), hall.at(end, middle, TRAY_HEIGHT))
    position = start + BRACKET_SPACING / 2
    while position < end:
        tray.box(hall.at(position - 0.02, wall, TRAY_HEIGHT - 0.03), hall.at(position + 0.02, far, TRAY_HEIGHT))
        position += BRACKET_SPACING
    for across, radius in CABLES:
        line, height = far + side * across, TRAY_HEIGHT + sheet + radius
        cables.tube(hall.at(start, line, height), hall.at(end, line, height), radius, sides=8)
    tray.build("cable_tray", surfaces.galvanised)
    cables.build("cables", surfaces.black_plastic, smooth=True)


def build_lamp_conduit(hall: Space, wall: float, side: int, surfaces: Surfaces) -> None:
    """Steel conduit under the rafters along each row of lamps, fed from the tray along the first
    rafter, with a round box and a short flex above each fitting."""
    height = HALL_CEILING - CONDUIT_RADIUS
    bays, rafters, rows = grid.bay_middles(hall), grid.rafter_lines(hall), batten_rows(hall)
    conduit, flexes = Parts(), Parts()
    feed = rafters[0] + 0.09 if rafters else bays[0]
    tray_edge = wall - side * (TRAY_OFF_WALL + TRAY_WIDTH / 2)
    furthest = max(rows, key=lambda row: abs(row - tray_edge))
    conduit.tube(hall.at(feed, tray_edge, TRAY_HEIGHT + 0.03), hall.at(feed, tray_edge, height), CONDUIT_RADIUS)
    conduit.tube(hall.at(feed, tray_edge, height), hall.at(feed, furthest, height), CONDUIT_RADIUS)
    add_round_box(conduit, hall.at(feed, tray_edge, height))
    for row in rows:
        conduit.tube(hall.at(min(feed, bays[0]), row, height), hall.at(bays[-1], row, height), CONDUIT_RADIUS)
        add_round_box(conduit, hall.at(feed, row, height))
        for bay in bays:
            x, y = hall.point(bay, row)
            add_round_box(conduit, (x, y, height))
            flexes.tube((x, y, height), (x, y, HALL_CEILING - BATTEN_DROP + BATTEN_TOP), 0.006, sides=6)
    conduit.build("lamp_conduit", surfaces.galvanised, smooth=True)
    flexes.build("lamp_flexes", surfaces.black_plastic, smooth=True)


def build_wall_conduit(hall: Space, wall: float, side: int, surfaces: Surfaces) -> None:
    """Two lines of conduit clipped along the top of the wall opposite the tray, the length of the hall."""
    start, end = hall.length_span
    conduit = Parts()
    for height, stand_off in ((WALL_CONDUIT_HEIGHT, 0.034), (WALL_CONDUIT_HEIGHT + 0.045, 0.034)):
        line = wall - side * stand_off
        conduit.tube(hall.at(start, line, height), hall.at(end, line, height), CONDUIT_RADIUS)
    position = start + 0.4
    while position < end:
        conduit.box(hall.at(position - 0.012, wall, WALL_CONDUIT_HEIGHT - 0.02),
                    hall.at(position + 0.012, wall - side * 0.05, WALL_CONDUIT_HEIGHT + 0.065))
        position += 1.1
    conduit.build("wall_conduit", surfaces.galvanised, smooth=True)


def add_round_box(parts: Parts, centre: tuple) -> None:
    """The round inspection box where conduit turns or branches."""
    x, y, z = centre
    parts.tube((x, y, z - 0.022), (x, y, z + 0.016), 0.034, sides=14)


def build_duct(hall: Space, line: float, surfaces: Surfaces) -> None:
    """A spiral duct under the rafters from one end wall most of the way along the hall, on trapeze hangers."""
    start, end = hall.length_span
    stop = start + (end - start) * DUCT_REACH
    height = HALL_CEILING - 0.03 - DUCT_RADIUS
    duct, hangers = Parts(), Parts()
    duct.tube(hall.at(start, line, height), hall.at(stop, line, height), DUCT_RADIUS, sides=24)
    joint = start + DUCT_JOINT_EVERY
    while joint < stop:
        add_duct_band(duct, hall, joint, line, height)
        joint += DUCT_JOINT_EVERY
    add_duct_band(duct, hall, stop - 0.02, line, height)
    for bay in grid.bay_middles(hall):
        if bay < stop:
            add_trapeze(hangers, hall, bay, line, height - DUCT_RADIUS, DUCT_RADIUS + 0.05)
    duct.build("duct", surfaces.galvanised, smooth=True)
    hangers.build("duct_hangers", surfaces.galvanised)


def add_duct_band(duct: Parts, hall: Space, along: float, line: float, height: float) -> None:
    """The raised band where two lengths of duct are joined, or where the last one is capped."""
    duct.tube(hall.at(along - 0.02, line, height), hall.at(along + 0.02, line, height), DUCT_RADIUS + 0.007, sides=24)


def add_trapeze(parts: Parts, hall: Space, along: float, line: float, height: float, half_width: float) -> None:
    """A bar under a duct or pipe, hung from the purlins by a threaded rod at each end."""
    parts.box(hall.at(along - 0.015, line - half_width - 0.02, height - 0.03),
              hall.at(along + 0.015, line + half_width + 0.02, height))
    for side in (-1, 1):
        x, y = hall.point(along, line + side * half_width)
        parts.tube((x, y, height - 0.03), (x, y, PURLIN_UNDERSIDE), 0.004, sides=6)


def build_sprinkler_main(hall: Space, line: float, surfaces: Surfaces) -> None:
    """A red sprinkler pipe under the rafters the length of the hall, with a head hanging from it in each bay."""
    start, end = hall.length_span
    height = HALL_CEILING - 0.02 - PIPE_RADIUS
    pipe, heads = Parts(), Parts()
    pipe.tube(hall.at(start, line, height), hall.at(end, line, height), PIPE_RADIUS, sides=14)
    for bay in grid.bay_middles(hall):
        x, y = hall.point(bay + 0.4, line)
        pipe.tube((x, y, height - PIPE_RADIUS - 0.05), (x, y, height), 0.014, sides=8)
        heads.tube((x, y, height - PIPE_RADIUS - 0.085), (x, y, height - PIPE_RADIUS - 0.05), 0.011, sides=8)
        heads.tube((x, y, height - PIPE_RADIUS - 0.09), (x, y, height - PIPE_RADIUS - 0.085), 0.026, sides=10)
        x, y = hall.point(bay - 0.5, line)
        pipe.tube((x, y, height), (x, y, PURLIN_UNDERSIDE), 0.004, sides=6)
    pipe.build("sprinkler_main", surfaces.red_paint, smooth=True)
    heads.build("sprinkler_heads", surfaces.threshold, smooth=True)
