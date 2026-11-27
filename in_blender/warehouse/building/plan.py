"""
The floor plan worked out from a layout: which cells are solid wall, which are
doorways, which indoor cells make up the hall and which the rooms, and every
metre of wall face with the space it looks into.

The map's letters are '#' wall, '.' indoor floor and 'o' ground outdoors. A wall
cell that holds a thing of kind "door" is a doorway: open up to the lintel and
solid above. Indoor cells that touch form a space; the largest space is the
hall, under the high roof, and the others are rooms with a suspended ceiling.
"""

from dataclasses import dataclass

from in_blender.warehouse.building.sizes import DECK_HEIGHT, INTO_WALL, OPENING_HEIGHT, PARAPET_HEIGHT
from in_blender.warehouse.measures import ROOM_CEILING

Cell = tuple[int, int]
# One step in cells (column, row) towards each side; rows count southwards.
STEPS = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
OPPOSITE = {"north": "south", "east": "west", "south": "north", "west": "east"}
OUTDOORS = "outdoors"


@dataclass(frozen=True)
class Space:
    """Indoor floor cells that touch each other: the hall, or one room."""
    cells: frozenset
    is_hall: bool
    number: int             # rooms are counted from the west; the hall is 0

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """West, south, east and north edge of the floor's bounding rectangle, in metres."""
        columns = [column for column, _ in self.cells]
        rows = [row for _, row in self.cells]
        return min(columns) - 0.5, -max(rows) - 0.5, max(columns) + 0.5, -min(rows) + 0.5

    @property
    def centre(self) -> tuple[float, float]:
        west, south, east, north = self.bounds
        return (west + east) / 2, (south + north) / 2

    @property
    def runs_east(self) -> bool:
        """Whether the space is longer from west to east than from south to north."""
        west, south, east, north = self.bounds
        return east - west >= north - south

    @property
    def length_span(self) -> tuple[float, float]:
        """Where the space begins and ends along its longer direction."""
        west, south, east, north = self.bounds
        return (west, east) if self.runs_east else (south, north)

    @property
    def width_span(self) -> tuple[float, float]:
        west, south, east, north = self.bounds
        return (south, north) if self.runs_east else (west, east)

    def point(self, along: float, across: float) -> tuple[float, float]:
        """The scene x and y of a place given along the space's length and across its width."""
        return (along, across) if self.runs_east else (across, along)

    def at(self, along: float, across: float, height: float) -> tuple[float, float, float]:
        """The same place as a point in the scene, at a height above the floor."""
        return *self.point(along, across), height


@dataclass(frozen=True)
class WallFace:
    """One metre of wall face between two heights: the side of a solid cell that an open cell looks at."""
    wall: Cell
    side: str               # which side of the wall cell: "north", "east", "south" or "west"
    front: Cell             # the open cell this face looks into
    low: float
    high: float

    @property
    def normal(self) -> tuple[float, float]:
        step = STEPS[self.side]
        return float(step[0]), float(-step[1])

    @property
    def middle(self) -> tuple[float, float]:
        normal = self.normal
        return self.wall[0] + normal[0] / 2, -self.wall[1] + normal[1] / 2

    @property
    def along(self) -> tuple[float, float]:
        """The direction along the face that has the open side on its left."""
        normal = self.normal
        return normal[1], -normal[0]

    @property
    def ends(self) -> tuple[tuple[float, float], tuple[float, float]]:
        (x, y), (dx, dy) = self.middle, self.along
        return (x - dx / 2, y - dy / 2), (x + dx / 2, y + dy / 2)


@dataclass(frozen=True)
class Doorway:
    """A wall cell with a door in it: a passage one cell long, open up to the lintel."""
    cell: Cell
    used_from: str          # the side the door is used from; its leaf sits just inside that face of the wall

    @property
    def centre(self) -> tuple[float, float]:
        return float(self.cell[0]), -float(self.cell[1])

    @property
    def outward(self) -> tuple[float, float]:
        """The step on the floor from the doorway's middle towards whoever uses the door."""
        step = STEPS[self.used_from]
        return float(step[0]), float(-step[1])

    @property
    def in_front(self) -> Cell:
        return neighbour(self.cell, self.used_from)

    @property
    def behind(self) -> Cell:
        return neighbour(self.cell, OPPOSITE[self.used_from])


def neighbour(cell: Cell, side: str) -> Cell:
    return cell[0] + STEPS[side][0], cell[1] + STEPS[side][1]


class Plan:
    def __init__(self, layout: dict):
        self.rows = layout["map"]
        self.columns_count, self.rows_count = len(self.rows[0]), len(self.rows)
        self.things = {tuple(thing["cell"]): thing for thing in layout["things"]}
        self.doors = {cell: thing for cell, thing in self.things.items() if thing["kind"] == "door"}
        self.spaces = find_spaces(self)
        self.hall = self.spaces[0]
        self.rooms = self.spaces[1:]
        self.space_at = {cell: space for space in self.spaces for cell in space.cells}

    def mark(self, cell: Cell) -> str:
        """The map's letter for a cell; everything beyond the map counts as outdoors."""
        column, row = cell
        inside = 0 <= row < self.rows_count and 0 <= column < self.columns_count
        return self.rows[row][column] if inside else "o"

    def is_doorway(self, cell: Cell) -> bool:
        return cell in self.doors

    def is_wall(self, cell: Cell) -> bool:
        return self.mark(cell) == "#" and cell not in self.doors

    def is_outdoors(self, cell: Cell) -> bool:
        return self.mark(cell) == "o"

    def cells(self) -> list[Cell]:
        return [(column, row) for row in range(self.rows_count) for column in range(self.columns_count)]

    def looks_into(self, cell: Cell):
        """What an open cell belongs to: its Space, OUTDOORS, or the doorway's own cell."""
        if cell in self.space_at:
            return self.space_at[cell]
        return OUTDOORS if self.is_outdoors(cell) else cell

    def top_of_wall(self, front: Cell) -> float:
        """How high a wall has to be built to be whole as seen from the open cell in front of it."""
        seen_from = self.looks_into(front)
        if seen_from == OUTDOORS:
            return PARAPET_HEIGHT
        if isinstance(seen_from, Space):
            return DECK_HEIGHT + INTO_WALL if seen_from.is_hall else ROOM_CEILING + INTO_WALL
        return OPENING_HEIGHT

    def wall_faces(self) -> list[WallFace]:
        """Every face of the walls: full height beside a floor, the jambs of a doorway, and the lintel over it."""
        faces = []
        for cell in self.cells():
            if self.mark(cell) != "#":
                continue
            for side in STEPS:
                front = neighbour(cell, side)
                if self.is_wall(front):
                    continue
                if self.is_wall(cell):
                    faces.append(WallFace(cell, side, front, 0.0, self.top_of_wall(front)))
                elif not self.is_doorway(front):
                    faces.append(WallFace(cell, side, front, OPENING_HEIGHT, self.top_of_wall(front)))
        return faces

    def faces_around(self, space: Space) -> list[WallFace]:
        """The full-height wall faces that look into a space."""
        return [face for face in self.wall_faces() if face.front in space.cells and face.low == 0.0]

    def doorways(self) -> list[Doorway]:
        return [Doorway(cell, door["facing"]) for cell, door in sorted(self.doors.items())]

    def doors_of(self, space: Space) -> list[Cell]:
        return [door for door in self.doors if any(neighbour(door, side) in space.cells for side in STEPS)]


def find_spaces(plan: Plan) -> list[Space]:
    """The hall first, then the rooms from west to east (and north to south)."""
    unseen = {cell for cell in plan.cells() if plan.mark(cell) == "."}
    groups = []
    while unseen:
        group, frontier = set(), [min(unseen)]
        while frontier:
            cell = frontier.pop()
            if cell in unseen:
                unseen.remove(cell)
                group.add(cell)
                frontier += [neighbour(cell, side) for side in STEPS]
        groups.append(frozenset(group))
    hall = max(groups, key=len)
    rooms = sorted((group for group in groups if group is not hall), key=min)
    return [Space(hall, True, 0)] + [Space(room, False, number + 1) for number, room in enumerate(rooms)]
