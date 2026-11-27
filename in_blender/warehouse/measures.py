"""
The measurements every part of the warehouse agrees on, so that walls, doors
and furniture built in different files fit each other.

The world is a grid of one-metre cells (src/scene_layout.py). The cell in column
c and row r has its centre at x = c, y = -r; x runs east, y north, z up. A wall
cell is solid from edge to edge, so walls are a metre thick and a doorway is a
passage a metre long.
"""

CELL = 1.0
HALL_CEILING = 3.6          # metres from the floor to the underside of the hall's roof structure
ROOM_CEILING = 2.7          # the three small rooms have a lower, suspended ceiling

DOOR_WIDTH, DOOR_HEIGHT = 0.92, 2.08        # the clear opening inside the frame
DOOR_FRAME = 0.04                           # width of the frame's profile on each side and on top
DOOR_SET_BACK = 0.08        # how far the closed leaf sits inside the wall, from the face it is used from

# Unit steps on the floor for each compass word used in a layout's "facing".
DIRECTIONS = {"north": (0.0, 1.0), "east": (1.0, 0.0), "south": (0.0, -1.0), "west": (-1.0, 0.0)}


def centre_of(cell: list[int]) -> tuple[float, float]:
    return float(cell[0]), -float(cell[1])


def is_wall(rows: list[str], column: int, row: int) -> bool:
    inside = 0 <= row < len(rows) and 0 <= column < len(rows[0])
    return inside and rows[row][column] == "#"


def is_outdoors(rows: list[str], column: int, row: int) -> bool:
    inside = 0 <= row < len(rows) and 0 <= column < len(rows[0])
    return not inside or rows[row][column] == "o"
