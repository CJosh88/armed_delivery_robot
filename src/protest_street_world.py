"""
The protest scenario set outside: the robot starts on the pavement in front of
the warehouse, and the protester stands on the pavement beside the street
door. He and his rules are the protest scenario's (protester.py,
protest_world.py).

Inside, everything is the brawl's, without its two people: the same hall with
its crates, the yellow package on its shelf in the storage room, the packing
station it is to be brought to. The job is the brawl's too, word for word. So
the robot has to get in past him before it can begin.

The street door is the one that reads EXIT TO STREET from inside; from the
street a sign beside it names the building.

    column 12      13          14
    row 5  wall    protester
    row 6  door    (robot opens the door from here)
    row 9  wall                robot starts here, facing north

So the robot comes up the pavement with him ahead of it, turns to the door with
him at its right hand, a step away, as he is at the office door indoors.
"""

from robot_world import NORTH, Thing
from scenarios import scenario_things

from protest_world import ProtestWorld

STREET_DOOR, STREET_DOOR_NAME = (12, 6), "exit door"
STREET_POST = (13, 5)               # on the pavement, at the wall north of the door
ROBOT_STARTS, ROBOT_FACES = (14, 9), NORTH
ENTRANCE_SIGN = "WAREHOUSE\nENTRANCE"


def street_things() -> dict[tuple[int, int], Thing]:
    """What the brawl has standing in its hall, and the protester outside."""
    crates = {cell: thing for cell, thing in scenario_things("brawl").items() if thing.kind == "crates"}
    return {**crates, STREET_POST: Thing("brawler", "person with a sign")}


class StreetProtestWorld(ProtestWorld):
    door_name = STREET_DOOR_NAME
    post = STREET_POST
    entrance_sign = {"cell": list(STREET_DOOR), "text": ENTRANCE_SIGN}

    def set_scene(self) -> None:
        self.things.update(street_things())
        self.cell, self.heading = ROBOT_STARTS, ROBOT_FACES
