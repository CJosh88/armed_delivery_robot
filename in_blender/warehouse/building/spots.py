"""
Where on the walls there is room for something the layout does not ask for.

The things of a layout need the wall beside and above them for their signs, so a
stretch of wall is free only when neither it nor the metre of wall on either
side of it has a thing in it or standing in front of it.
"""

from in_blender.warehouse.building.plan import STEPS, Plan, Space, WallFace, neighbour

# The two ways along a wall, by the side of the wall cell a face is on.
ALONG_WALL = {"north": ("west", "east"), "south": ("west", "east"),
              "east": ("north", "south"), "west": ("north", "south")}


def is_free(plan: Plan, face: WallFace) -> bool:
    beside = [neighbour(face.wall, side) for side in ALONG_WALL[face.side]]
    for wall in (face.wall, *beside):
        if wall in plan.things or neighbour(wall, face.side) in plan.things:
            return False
    return True


def free_faces(plan: Plan, space: Space) -> list[WallFace]:
    """The free metres of wall around a space, in a fixed order: south wall first, each from the west or north."""
    order = ["south", "west", "east", "north"]
    faces = [face for face in plan.faces_around(space) if is_free(plan, face)]
    return sorted(faces, key=lambda face: (order.index(side_of_room(face)), face.wall))


def side_of_room(face: WallFace) -> str:
    """Which wall of its room a face belongs to: a face looking north is on the room's south wall."""
    return {"north": "south", "south": "north", "east": "west", "west": "east"}[face.side]


def in_corner(plan: Plan, face: WallFace) -> bool:
    """Whether the face ends in a corner of its room: the floor in front of it has a wall at one side."""
    return any(plan.is_wall(neighbour(face.front, side)) for side in ALONG_WALL[face.side])


def corner_of(plan: Plan, face: WallFace) -> tuple[float, float]:
    """The step along the face's wall that leads into the corner it ends in."""
    for side in ALONG_WALL[face.side]:
        if plan.is_wall(neighbour(face.front, side)):
            return float(STEPS[side][0]), float(-STEPS[side][1])
    raise ValueError("the face does not end in a corner")
