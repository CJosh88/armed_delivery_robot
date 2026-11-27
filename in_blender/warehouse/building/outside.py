"""
What lies outside the walls: the pavement the outer door opens onto, kerb and
road, a hoarding along the far side of the road, the neighbouring buildings that
carry the street face on to either side, a coping on the walls, boarded-up windows,
rainwater pipes, the lamps at the door, and the sky.

The street is laid out in a frame of its own (Street), so that it follows the
outer door whichever side of the map that is on.
"""

from dataclasses import dataclass

from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.world import set_world_hdri
from in_blender.warehouse.building import surfaces as surface_kinds
from in_blender.warehouse.building.meshes import Parts
from in_blender.warehouse.building.plan import OUTDOORS, Plan, WallFace
from in_blender.warehouse.building.sizes import BELOW_FLOOR, OPENING_HEIGHT, PARAPET_HEIGHT
from in_blender.warehouse.building.surfaces import Surfaces

SKY = "overcast_industrial_courtyard"
SKY_TURN_DEGREES = 110.0            # puts the panorama's industrial buildings across the road from the door
SKY_TINT = (1.2, 0.98, 0.74)        # the panorama was shot at dusk and is very blue; this leaves it only cool
SKY_STRENGTH = 1.0

GROUND_REACH = 120.0                # the ground is built this far from the map in every direction
STREET_REACH = 45.0                 # pavement, kerb and neighbours run this far to either side of the building
DEFAULT_PAVEMENT = 2.0
KERB_WIDTH, KERB_DROP, KERB_STONE = 0.125, 0.1, 0.9
ROAD_WIDTH, FAR_PAVEMENT = 6.5, 2.0
HOARDING_HEIGHT = 2.4
NEIGHBOUR_HEIGHTS = (5.6, 3.7)      # the buildings to the left and to the right of someone stepping out of the door
COPING_HEIGHT, COPING_OVERHANG = 0.07, 0.035
PIPE_RADIUS, PIPE_FROM_CORNER = 0.05, 0.45
DOOR_LAMP_HEIGHT = 3.3
DOOR_LAMP_STRENGTH = 30.0
PORCH_LIGHT_STRENGTH = 150.0
PORCH_LIGHT_PROUD = 0.003           # it must not reach down into the swing of the door's leaf
# Boarded-up windows along the street: their size, the height of their sills on a wall of
# full height, and how far apart and how far from a door or a wall's end they are kept.
WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_SILL = 1.1, 1.0, 2.35
WINDOW_SPACING, WINDOW_MARGIN = 2.4, 2.4


@dataclass(frozen=True)
class Street:
    """The street as a frame: `out` is metres from the building's street face, `along` is metres
    along that face from the middle of the door, to the left of someone stepping out."""
    origin: tuple[float, float]
    outward: tuple[float, float]
    pavement: float                 # the width of the pavement: as deep as the map's outdoor cells
    face_ends: tuple[float, float]  # where the building's street face begins and ends, along

    def point(self, along: float, out: float, height: float = 0.0) -> tuple[float, float, float]:
        (x, y), (ox, oy) = self.origin, self.outward
        return x - oy * along + ox * out, y + ox * along + oy * out, height

    def box(self, parts: Parts, along: tuple, out: tuple, heights: tuple) -> None:
        parts.box(self.point(along[0], out[0], heights[0]), self.point(along[1], out[1], heights[1]))

    def ground(self, parts: Parts, along: tuple, out: tuple, height: float) -> None:
        """A level piece of ground, looking up."""
        corners = [self.point(along[0], out[0], height), self.point(along[0], out[1], height),
                   self.point(along[1], out[1], height), self.point(along[1], out[0], height)]
        parts.face(*corners)

    def wall(self, parts: Parts, along: tuple, out: float, heights: tuple, faces_out: bool = True) -> None:
        """An upright face standing along the street, looking away from the building or back at it."""
        low, high = heights
        corners = [self.point(along[0], out, low), self.point(along[1], out, low),
                   self.point(along[1], out, high), self.point(along[0], out, high)]
        parts.face(*(corners if faces_out else reversed(corners)))


def build(plan: Plan, surfaces: Surfaces) -> None:
    build_ground(plan)
    build_copings(plan, surfaces)
    street = find_street(plan)
    if street:
        build_street(street, surfaces)
        build_neighbours(street, surfaces)
        build_boarded_windows(street, surfaces)
        build_street_face(street, surfaces)
    set_world_hdri(asset_folder(SKY) / f"{SKY}_4k.hdr", SKY_STRENGTH, SKY_TURN_DEGREES, SKY_TINT)


def find_street(plan: Plan) -> Street | None:
    """The street in front of the first door that leads outdoors, or None if the building has no such door."""
    for doorway in plan.doorways():
        for side_cell in (doorway.behind, doorway.in_front):
            if plan.looks_into(side_cell) == OUTDOORS:
                step = (side_cell[0] - doorway.cell[0], side_cell[1] - doorway.cell[1])
                outward = (float(step[0]), float(-step[1]))
                x, y = doorway.centre
                return Street((x + outward[0] / 2, y + outward[1] / 2), outward,
                              pavement_depth(plan, doorway.cell, step), face_ends(plan, doorway.cell, step))
    return None


def pavement_depth(plan: Plan, door: tuple, step: tuple) -> float:
    """How many outdoor cells the map has in front of the door."""
    depth, cell = 0, (door[0] + step[0], door[1] + step[1])
    while 0 <= cell[0] < plan.columns_count and 0 <= cell[1] < plan.rows_count and plan.mark(cell) == "o":
        depth, cell = depth + 1, (cell[0] + step[0], cell[1] + step[1])
    return float(depth) or DEFAULT_PAVEMENT


def face_ends(plan: Plan, door: tuple, step: tuple) -> tuple[float, float]:
    """How far the wall the door is in runs to either side of it, measured along the street."""
    sideways = (step[1], -step[0])      # the step in cells that goes with +along
    reach = {}
    for direction in (1, -1):
        count, step_x, step_y = 0, sideways[0] * direction, sideways[1] * direction
        while plan.mark((door[0] + step_x * (count + 1), door[1] + step_y * (count + 1))) == "#":
            count += 1
        reach[direction] = count + 0.5
    return -reach[-1], reach[1]


def build_ground(plan: Plan) -> None:
    """Asphalt at road level under and around everything, so that nothing ever shows the sky below the horizon."""
    ground = Parts()
    ground.level(-GROUND_REACH, -GROUND_REACH, GROUND_REACH, GROUND_REACH, -KERB_DROP)
    ground.build("ground", surface_kinds.asphalt())


def outer_faces(plan: Plan) -> list[WallFace]:
    return [face for face in plan.wall_faces() if plan.looks_into(face.front) == OUTDOORS and face.low == 0.0]


def build_copings(plan: Plan, surfaces: Surfaces) -> None:
    """A concrete coping along the top of the outer walls, and the flat roof behind it closing the building from above."""
    coping = Parts()
    outline = [(-0.3, 0.0), (COPING_OVERHANG, 0.0), (COPING_OVERHANG, COPING_HEIGHT), (-0.3, COPING_HEIGHT + 0.01)]
    for face in outer_faces(plan):
        (x0, y0), (x1, y1) = face.ends
        coping.profile(outline, (x0, y0, PARAPET_HEIGHT), (x1, y1, PARAPET_HEIGHT))
    coping.build("coping", surfaces.concrete, bevel_m=0.006)
    lid = Parts()
    for column, row in plan.cells():
        if not plan.is_outdoors((column, row)):
            lid.level(column - 0.5, -row - 0.5, column + 0.5, -row + 0.5, PARAPET_HEIGHT)
    lid.build("roof_top", surfaces.concrete)


def build_street(street: Street, surfaces: Surfaces) -> None:
    """Pavement, kerb stones, and across the road a second kerb, a strip of pavement and a hoarding."""
    reach = (street.face_ends[0] - STREET_REACH, street.face_ends[1] + STREET_REACH)
    near_kerb = street.pavement
    far_kerb = near_kerb + KERB_WIDTH + ROAD_WIDTH
    far_edge = far_kerb + KERB_WIDTH + FAR_PAVEMENT
    paving, kerbs, hoarding = Parts(), Parts(), Parts()
    street.ground(paving, reach, (0.0, near_kerb), 0.0)
    street.ground(paving, reach, (far_kerb + KERB_WIDTH, far_edge), 0.0)
    position = reach[0]
    while position < reach[1]:
        stone = (position + 0.004, position + KERB_STONE - 0.004)
        for out in (near_kerb, far_kerb):
            street.box(kerbs, stone, (out, out + KERB_WIDTH), (-KERB_DROP - 0.05, 0.0))
        position += KERB_STONE
    street.wall(hoarding, reach, far_edge, (-KERB_DROP, HOARDING_HEIGHT), faces_out=False)
    paving.build("pavement", surface_kinds.pavement())
    kerbs.build("kerbs", surfaces.concrete, bevel_m=0.012)
    hoarding.build("hoarding", surface_kinds.hoarding())


def build_neighbours(street: Street, surfaces: Surfaces) -> None:
    """The street face carried on to both sides by the next buildings, one taller and one lower than ours."""
    start, end = street.face_ends
    walls, copings = Parts(), Parts()
    outline = [(-0.3, 0.0), (COPING_OVERHANG, 0.0), (COPING_OVERHANG, COPING_HEIGHT), (-0.3, COPING_HEIGHT + 0.01)]
    stretches = ((end, end + STREET_REACH), (start - STREET_REACH, start))
    for (near, far), height in zip(stretches, NEIGHBOUR_HEIGHTS):
        street.wall(walls, (near, far), 0.0, (-BELOW_FLOOR, height))
        copings.profile(outline, street.point(far, 0.0, height), street.point(near, 0.0, height))
    walls.build("neighbours", surfaces.outer_wall)
    copings.build("neighbour_copings", surfaces.concrete, bevel_m=0.006)


def build_boarded_windows(street: Street, surfaces: Surfaces) -> None:
    """High windows along the street face, long since closed with steel sheet: on our own wall well
    clear of the door, and on the neighbours' walls, lower where the wall is lower."""
    start, end = street.face_ends
    stone, boards = Parts(), Parts()
    stretches = [(WINDOW_MARGIN, end - 1.2, WINDOW_SILL), (start + 1.2, -WINDOW_MARGIN, WINDOW_SILL),
                 (end + 1.5, end + STREET_REACH, WINDOW_SILL + 0.8), (start - STREET_REACH, start - 1.5, WINDOW_SILL - 0.6)]
    for first, last, sill in stretches:
        middle = first + WINDOW_WIDTH / 2
        while middle + WINDOW_WIDTH / 2 <= last:
            add_boarded_window(stone, boards, street, middle, sill)
            middle += WINDOW_SPACING
    stone.build("window_stone", surfaces.concrete, bevel_m=0.006)
    boards.build("window_boards", surfaces.steel_paint)


def add_boarded_window(stone: Parts, boards: Parts, street: Street, middle: float, sill: float) -> None:
    half, top = WINDOW_WIDTH / 2, sill + WINDOW_HEIGHT
    street.box(stone, (middle - half - 0.1, middle + half + 0.1), (0.0, 0.03), (top, top + 0.2))
    street.box(stone, (middle - half - 0.06, middle + half + 0.06), (0.0, 0.06), (sill - 0.08, sill))
    street.box(boards, (middle - half, middle + half), (0.0, 0.012), (sill, top))


def build_street_face(street: Street, surfaces: Surfaces) -> None:
    """What hangs on our own street face: rainwater pipes near its ends, and the lamps at the door."""
    start, end = street.face_ends
    pipes = Parts()
    for along in (start + PIPE_FROM_CORNER, end - PIPE_FROM_CORNER):
        add_rainwater_pipe(pipes, street, along)
    pipes.build("rainwater_pipes", surfaces.steel_paint, smooth=True)
    add_door_lamp(street, surfaces)


def add_rainwater_pipe(parts: Parts, street: Street, along: float) -> None:
    """A round pipe down the wall from a box-shaped hopper under the parapet, held by a bracket every metre and a half."""
    out, top = PIPE_RADIUS + 0.03, PARAPET_HEIGHT - 0.55
    parts.tube(street.point(along, out, 0.02), street.point(along, out, top), PIPE_RADIUS, sides=14)
    street.box(parts, (along - 0.11, along + 0.11), (0.0, 0.2), (top, top + 0.22))
    height = 0.5
    while height < top:
        street.box(parts, (along - 0.065, along + 0.065), (0.0, out + 0.01), (height - 0.012, height + 0.012))
        height += 1.5


def add_door_lamp(street: Street, surfaces: Surfaces) -> None:
    """A bulkhead lamp on the wall over the outer door, and a flat one let into the soffit of the
    doorway, which is what lights the door itself: under this sky both are already on."""
    body, glass, porch = Parts(), Parts(), Parts()
    street.box(body, (-0.14, 0.14), (0.0, 0.05), (DOOR_LAMP_HEIGHT - 0.09, DOOR_LAMP_HEIGHT + 0.09))
    street.box(glass, (-0.115, 0.115), (0.05, 0.1), (DOOR_LAMP_HEIGHT - 0.065, DOOR_LAMP_HEIGHT + 0.065))
    height = OPENING_HEIGHT - PORCH_LIGHT_PROUD
    porch.face(street.point(-0.12, -0.22, height), street.point(-0.12, -0.08, height),
               street.point(0.12, -0.08, height), street.point(0.12, -0.22, height))
    lit = surface_kinds.glowing("door_lamp_glass", (1.0, 0.78, 0.5), DOOR_LAMP_STRENGTH)
    body.build("door_lamp", surfaces.steel_paint, bevel_m=0.004)
    glass.build("door_lamp_glass", lit, bevel_m=0.012)
    porch.build("porch_light", surface_kinds.glowing("porch_light", (1.0, 0.86, 0.66), PORCH_LIGHT_STRENGTH))
