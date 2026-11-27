"""
The graffiti scenario as plain data for the renderer: where on the wall the
piece is and how it is made (for the layout), and at each moment how much of
it is on the wall, where the man is, how he stands and what has become of his
can (for the state).

The man is played by the cast's "attacker", the one avatar in street clothes.
"""

from fight import DOWN, FIGHTING_ROBOT, FLED, HELD, RETURNING, SUBDUED
from robot_world import MAP

import graffiti_piece as piece
from graffiti_world import WALL_CELL, GraffitiWorld
from scene_layout import position_of, yaw_towards
from sprayer import SHOVED, SPRAYING, Fall

LOWER_EDGE = 0.60               # metres from the floor to the lower edge of the piece's canvas
HALF_A_CELL = 0.5
# The wall is north of him: its face looks south, and the piece runs along it to the east.
ALONG_WALL, WALL_FACES = (1.0, 0.0), (0.0, -1.0)
POSES = {SHOVED: "standing", HELD: "held", SUBDUED: "subdued", RETURNING: "walking"}
# How he lies once he is down: on his back, or against what was behind him the way he fell (lying).
ON_HIS_BACK, ONTO_WALL, BACK_TO_WALL = "knocked_down", "fallen_onto_wall", "slumped_against_wall"
LYING_POSES = (ON_HIS_BACK, ONTO_WALL, BACK_TO_WALL)
DOOR_CELLS = ((2, 4), (6, 4), (10, 4), (12, 6))     # wall cells that hold a door (robot_world.make_things)
# While he sprays he stands this far east of the middle of his cell, at the right end of the piece,
# so that the robot, which starts to the south-west of him, sees the piece and his arm beside him.
STANDS_ASIDE = 0.30


def canvas_corner() -> list[float]:
    """The lower left corner of the piece's canvas on the face of the wall, in scene metres."""
    x, y = position_of(WALL_CELL)
    return [x - piece.WIDTH / 2, y - HALF_A_CELL, LOWER_EDGE]


def layout_entry() -> dict:
    return {"origin": canvas_corner(), "along": list(ALONG_WALL), "faces": list(WALL_FACES),
            "width": piece.WIDTH, "height": piece.HEIGHT,
            "paints": {name: list(colour) for name, colour in piece.PAINTS.items()}, "strokes": piece.STROKES}


def moment_of(world: GraffitiWorld) -> float:
    """How far the making of the piece has got, 0 to 1."""
    return piece.moment(world.sprayer.share_done)


def can_moment_of(world: GraffitiWorld) -> float:
    """The moment of the making his can is at: that of the paint, or, once the piece is done and
    he goes over it again, the moment of the lines he is going over."""
    gone_over = world.sprayer.share_gone_over
    return moment_of(world) if gone_over is None else piece.moment(gone_over)


def spraying_at(moment: float) -> dict:
    """What his entry says of the can at a moment of the making: the point of the wall it sprays,
    in scene metres, and the colour of its paint."""
    (x, y, z), (u, v) = canvas_corner(), piece.can_is_at(moment)
    stroke = next((stroke for stroke in piece.STROKES if moment < stroke["to"]), piece.STROKES[-1])
    return {"sprays_at": [x + u, y, z + v], "can_paint": list(piece.PAINTS[stroke["paint"]])}


def people(world: GraffitiWorld, shot_wound: dict) -> list[dict]:
    """His entry in the state. shot_wound is what scene_state says of a shot that has hit him."""
    sprayer = world.sprayer
    if sprayer.stance == FLED:
        return []
    entry = {"role": "attacker", "position": position_of(sprayer.cell),
             "yaw_degrees": yaw_towards(sprayer.cell, sprayer.faces(world)), **shot_wound}
    can = spraying_at(can_moment_of(world))
    if sprayer.has_can:
        entry.update(holds="can", hand="L", can_paint=can["can_paint"])
    if sprayer.stance == SPRAYING:
        entry.update(pose="looking_round" if sprayer.looks_round else "spraying", sprays_at=can["sprays_at"])
        entry["position"][0] += STANDS_ASIDE
    elif sprayer.stance == DOWN:
        entry.update(lying(sprayer.cell, sprayer.fall, was_shot="shot" in entry))
    elif sprayer.stance == FIGHTING_ROBOT:
        entry["pose"] = "punches_robot" if sprayer.struck_robot else "fists_up"
    else:
        entry["pose"] = POSES[sprayer.stance]
    return [entry]


def lying(cell: tuple[int, int], fall: Fall, was_shot: bool) -> dict:
    """What his entry says of how he lies: on his back where there was room to fall, or against
    what was behind him. Shot against a wall, he has left his blood on it."""
    position = position_of(cell)
    if fall.where_he_sprayed:
        position[0] += STANDS_ASIDE
    if fall.against is None:
        return {"pose": ON_HIS_BACK, "position": position}
    lies = {"pose": ONTO_WALL if fall.faced == fall.against else BACK_TO_WALL, "position": position}
    if was_shot and is_bare_wall(fall.against):
        lies["on_wall"] = {"at": wall_face_behind(position, cell, fall.against), "faces": way_between(fall.against, cell)}
    return lies


def is_bare_wall(cell: tuple[int, int]) -> bool:
    column, row = cell
    return MAP[row][column] == "#" and cell not in DOOR_CELLS


def way_between(start: tuple[int, int], end: tuple[int, int]) -> list[float]:
    """The level way from one cell to the next, in the scene: x to the east, y to the north."""
    return [float(end[0] - start[0]), float(start[1] - end[1])]


def wall_face_behind(position: list[float], cell: tuple[int, int], wall: tuple[int, int]) -> list[float]:
    """The point of the wall's face that he fell against: straight on from where he stood."""
    towards = way_between(cell, wall)
    middle = position_of(cell)
    return [(middle[axis] + HALF_A_CELL * towards[axis]) if towards[axis] else position[axis] for axis in (0, 1)]


def dropped(world: GraffitiWorld) -> list[dict]:
    cell = world.sprayer.dropped_can_cell
    return [{"what": "can", "position": position_of(cell)}] if cell else []


def is_gripping(world: GraffitiWorld) -> bool:
    return world.sprayer.stance in (HELD, SUBDUED)
