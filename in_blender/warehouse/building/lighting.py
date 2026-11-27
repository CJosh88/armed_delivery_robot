"""
The light fittings and the light they give. A row of twin fluorescent battens
hangs along the hall, one in each bay, on rods from the purlins; each room has
one panel let into its suspended ceiling. The tubes and panels themselves are
what shines: there are no invisible lamps.

Not every fitting is as good as new. The tubes differ a little in colour and
strength, and the batten furthest from the street door has one dead tube and
one tired one, which leaves that end of the hall dimmer.
"""

from in_blender.warehouse.building import ceilings, grid
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import OUTDOORS, Plan, Space
from in_blender.warehouse.building.sizes import RAFTER_DEPTH
from in_blender.warehouse.building.surfaces import Surfaces, glowing, plain
from in_blender.warehouse.measures import HALL_CEILING, ROOM_CEILING

ROW_WIDTH = 4.5                     # a hall wider than this has two rows of fittings, and so on
BATTEN_DROP = 0.2                   # the fittings hang this far below the rafters
BATTEN_LENGTH = 1.27
# The fitting's cross-section, across and up from its own line: a deep white trough, open below, with
# the spine that holds the control gear on its back. The trough's rim cuts the light off some way up
# the walls, which leaves their tops in half-shadow.
BATTEN_OUTLINE = [(-0.14, -0.085), (-0.137, -0.085), (-0.047, 0.03), (0.047, 0.03), (0.137, -0.085), (0.14, -0.085),
                  (0.05, 0.035), (0.05, 0.075), (-0.05, 0.075), (-0.05, 0.035)]
BATTEN_TOP = 0.075
TUBE_HEIGHT = -0.005                # the tubes lie inside the trough, just above its rim
TUBE_LENGTH, TUBE_RADIUS, TUBE_APART = 1.2, 0.013, 0.064
TUBE_STRENGTH = 280.0               # a new tube, in the units of a material's emission strength
# Colour and share of full strength of each tube in turn: no two tubes age alike.
TUBES = [((1.0, 0.95, 0.86), 1.0), ((1.0, 0.92, 0.8), 0.9), ((0.95, 1.0, 0.88), 1.0), ((1.0, 0.96, 0.9), 0.82),
         ((1.0, 0.94, 0.84), 0.95), ((0.97, 1.0, 0.92), 0.88)]
TIRED_TUBE = ((1.0, 0.78, 0.66), 0.4)
DEAD_TUBE = (0.45, 0.44, 0.42)
PANEL_STRENGTH = 38.0
# Colour and share of full strength of each room's panel in turn, from the west.
PANELS = [((0.94, 0.97, 1.0), 1.0), ((1.0, 0.9, 0.74), 0.85), ((1.0, 0.97, 0.88), 0.8)]
PANEL_FRAME = 0.02


def build(plan: Plan, surfaces: Surfaces) -> None:
    build_battens(plan, surfaces)
    for room in plan.rooms:
        build_panel(room, surfaces)


def batten_rows(hall: Space) -> list[float]:
    """Where the rows of fittings hang, as positions across the hall's width: one row down the
    middle of a narrow hall, more rows evenly spread in a wide one."""
    low, high = hall.width_span
    rows = max(1, round((high - low) / ROW_WIDTH))
    return [low + (high - low) * (row + 0.5) / rows for row in range(rows)]


def tired_bay(plan: Plan, bays: list[float]) -> int | None:
    """The bay whose fitting is failing: the one furthest from the door to the street. A hall
    with a single bay, or without such a door, is spared it."""
    outer = [doorway for doorway in plan.doorways() if plan.looks_into(doorway.behind) == OUTDOORS]
    if not outer or len(bays) < 2:
        return None
    door = outer[0].centre[0] if plan.hall.runs_east else outer[0].centre[1]
    return max(range(len(bays)), key=lambda number: abs(bays[number] - door))


def build_battens(plan: Plan, surfaces: Surfaces) -> None:
    hall, bodies, hangers = plan.hall, Parts(), Parts()
    bays = grid.bay_middles(hall)
    tired = tired_bay(plan, bays)
    fittings = [(number, along, across) for number, along in enumerate(bays) for across in batten_rows(hall)]
    for count, (number, along, across) in enumerate(fittings):
        add_batten_body(bodies, hangers, hall, along, across)
        for side in (0, 1):
            if number == tired:
                tube = TIRED_TUBE if side else None
            else:
                tube = TUBES[(2 * count + side) % len(TUBES)]
            add_tube(hall, along, across + (side - 0.5) * TUBE_APART, tube, f"tube_{count}_{side}")
    bodies.build("battens", surfaces.white_metal)
    hangers.build("batten_rods", surfaces.galvanised, smooth=True)


def add_batten_body(bodies: Parts, hangers: Parts, hall: Space, along: float, across: float) -> None:
    """The white steel trough of a fitting, its lamp holders, and the two rods it hangs on."""
    height = HALL_CEILING - BATTEN_DROP
    half = BATTEN_LENGTH / 2
    bodies.profile(BATTEN_OUTLINE, hall.at(along - half, across, height), hall.at(along + half, across, height))
    for end in (-1, 1):
        for side in (-0.5, 0.5):
            x, y = hall.point(along + end * (TUBE_LENGTH / 2 + 0.012), across + side * TUBE_APART)
            bodies.box((x - 0.016, y - 0.016, height + TUBE_HEIGHT - 0.016), (x + 0.016, y + 0.016, height + 0.03))
        x, y = hall.point(along + end * 0.42, across)
        hangers.tube((x, y, height + BATTEN_TOP), (x, y, HALL_CEILING + RAFTER_DEPTH), radius=0.004, sides=6)


def add_tube(hall: Space, along: float, across: float, tube: tuple | None, name: str) -> None:
    """One fluorescent tube under a fitting, lit in its own colour, or dead and grey when tube is None."""
    height = HALL_CEILING - BATTEN_DROP + TUBE_HEIGHT
    half = TUBE_LENGTH / 2
    glass = Parts()
    glass.tube(hall.at(along - half, across, height), hall.at(along + half, across, height), TUBE_RADIUS)
    if tube is None:
        glass.build(name, plain(name, DEAD_TUBE, roughness=0.25), smooth=True)
    else:
        colour, share = tube
        glass.build(name, glowing(name, colour, TUBE_STRENGTH * share), smooth=True)


def build_panel(room: Space, surfaces: Surfaces) -> None:
    """A square light panel in the ceiling tile at the middle of a room, with its white frame."""
    west, south, east, north = ceilings.tile_around(room, room.centre)
    colour, share = PANELS[(room.number - 1) % len(PANELS)]
    height, inset = ROOM_CEILING - 0.004, PANEL_FRAME
    panel = Parts()
    panel.level(west + inset, south + inset, east - inset, north - inset, height, faces_up=False)
    panel.build(f"panel_{room.number}", glowing(f"panel_{room.number}", colour, PANEL_STRENGTH * share))
    frame = Parts()
    for low, high in (((west, south), (east, south + inset)), ((west, north - inset), (east, north)),
                      ((west, south), (west + inset, north)), ((east - inset, south), (east, north))):
        frame.box((*low, height - 0.006), (*high, ROOM_CEILING))
    frame.build(f"panel_frame_{room.number}", surfaces.white_metal)

