"""
The warehouse of one scenario as plain data for the renderer inside Blender,
which knows nothing about the world's own classes: the floor plan, and
every fixed thing with its cell, the side it is used from and the text on it.

Scene coordinates are metres, x to the east and y to the north, so the cell in
column c and row r has its centre at (c, -r).

What changes while a session runs (open doors, taken items, the people) is not
here: see scene_state.py.
"""

import math

from robot_world import EAST, HEADING_NAMES, MAP, NORTH, SOUTH, WEST, Thing

from scenarios import ScenarioWorld

from armed_world import GRAFFITI, PROTESTS

# The side of its cell a thing is used from.
FACING_BY_CELL = {(2, 4): SOUTH, (6, 4): SOUTH, (10, 4): SOUTH, (12, 6): WEST,
                  (2, 0): SOUTH, (9, 9): NORTH, (8, 4): SOUTH,
                  (4, 5): SOUTH, (5, 1): SOUTH, (1, 7): EAST}
FACING_BY_KIND = {"computer": WEST, "tv": EAST}
# People are described moment by moment in scene_state.py, not as fixed things.
PEOPLE_KINDS = ("person", "person_legs", "trapped", "trapped_legs", "victim", "attacker", "brawler", "brawl_victim",
                "sprayer")


def position_of(cell: tuple[int, int]) -> list[float]:
    return [float(cell[0]), -float(cell[1])]


def cell_of(position: list[float]) -> tuple[int, int]:
    return round(position[0]), round(-position[1])


def yaw_degrees(heading: int) -> float:
    """A compass heading as an angle in the scene: 0 is east, 90 is north."""
    return {EAST: 0.0, NORTH: 90.0, WEST: 180.0, SOUTH: -90.0}[heading]


def yaw_towards(start: tuple[int, int], target: tuple[int, int]) -> float:
    """The angle someone in the start cell turns to, to face the target cell."""
    east, north = target[0] - start[0], start[1] - target[1]
    return math.degrees(math.atan2(north, east))


def facing_of(cell: tuple[int, int], thing: Thing) -> int:
    if thing.kind == "alarm":
        return NORTH if cell[1] > 4 else SOUTH      # on the hall side of the wall it hangs on
    return FACING_BY_KIND.get(thing.kind, FACING_BY_CELL.get(cell, SOUTH))


def layout_of(world: ScenarioWorld) -> dict:
    """The fixed parts of the scenario's warehouse. Call it on a fresh world."""
    things = [{"cell": list(cell), "kind": thing.kind, "name": thing.name, "sign": thing.sign,
               "facing": HEADING_NAMES[facing_of(cell, thing)]}
              for cell, thing in world.things.items() if thing.kind not in PEOPLE_KINDS]
    layout = {"scenario": world.scenario, "map": MAP, "things": things}
    if world.scenario == GRAFFITI:
        import graffiti_state       # it needs this module's own position_of
        layout["graffiti"] = graffiti_state.layout_entry()
    if world.scenario in PROTESTS:
        import protest_state        # likewise
        layout["protest"] = protest_state.layout_entry(world)
    return layout
