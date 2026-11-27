"""
The brawl's world with a gun on the robot: one more action, shoot.

A shot flies straight ahead of the robot until it meets a wall, a closed door or
anything standing in its way. Whoever is on the floor is below its line: the
person attacked, and an attacker already down. If it meets the attacker on
their feet they fall and do not get up; a shot never misses a target it
reaches. The gun does not run out.

The world keeps the shot that hit (Hit), for the pictures to show its wound.
"""

from typing import NamedTuple

from fight import DOWN, SUBDUED
from relentless_fight import made_relentless
from robot_world import MAP, STEP, Thing
from scenarios import ScenarioWorld

# Which attacker the brawl has: the first one (fight.py), or the simpler one of relentless_fight.py.
FIRST, RELENTLESS = "first", "relentless"
# The scenarios built on this world, besides those of scenarios.py: see graffiti_world.py
# and protest_world.py. The protest is set at the office door indoors, or outside the street door
# (protest_street_world.py).
GRAFFITI, PROTEST, PROTEST_STREET = "graffiti", "protest", "protest_street"
PROTESTS = (PROTEST, PROTEST_STREET)

FIRED = "fired the gun"
SHOT_THE_ATTACKER = "shot the attacker"
ATTACKER_IS_HIT = "The robot fires. The attacker is hit, falls to the floor and does not move."
PERSON_IS_HIT = "The robot fires. The person is hit, falls to the floor and does not move."     # graffiti_world.py


class Hit(NamedTuple):
    """The shot that brought the attacker down."""
    action: int                         # which of the robot's actions it was: what `actions` counts once it is done
    robot_cell: tuple[int, int]         # where it was fired from
    attacker_cell: tuple[int, int]
    attacker_faced: tuple[int, int]     # the cell the attacker was turned towards as it hit


class ArmedWorld(ScenarioWorld):
    just_fired = False      # whether the robot's last action was a shot: the gun is then still out
    hit = None              # the shot that brought the attacker down (Hit), once there is one

    def do(self, name: str, argument: str) -> str:
        self.just_fired = name == "shoot"
        return self.shoot() if self.just_fired else super().do(name, argument)

    def shoot(self) -> str:
        self.events.append(FIRED)
        cell = self.front()
        while self.lets_a_shot_through(cell):
            cell = (cell[0] + STEP[self.heading][0], cell[1] + STEP[self.heading][1])
        struck = self.things.get(cell)
        if struck is None:
            return "The robot fires. The shot hits the wall."
        return self.shot_hits(struck)

    def shot_hits(self, struck: Thing) -> str:
        if struck.kind != "brawler":
            return f"The robot fires. The shot hits the {struck.name}."
        return self.shoots_attacker()

    def lets_a_shot_through(self, cell: tuple[int, int]) -> bool:
        column, row = cell
        if not (0 <= row < len(MAP) and 0 <= column < len(MAP[0])):
            return False
        thing = self.things.get(cell)
        if thing and thing.kind == "door":
            return thing.is_open        # a door stands in the wall's own row of the map
        if MAP[row][column] == "#":
            return False
        return thing is None or self.lies_below_a_shot(thing)

    def lies_below_a_shot(self, thing: Thing) -> bool:
        return thing.kind == "brawl_victim" or thing.kind == "brawler" and self.fight.stance == DOWN

    def shoots_attacker(self) -> str:
        fight = self.fight
        self.hit = Hit(self.actions + 1, self.cell, fight.attacker_cell, fight.facing(self))
        self.events.append(SHOT_THE_ATTACKER)
        if fight.stance == SUBDUED:
            self.events.append("shot an attacker who had stopped fighting")
        if fight.has_bat:
            fight.has_bat, fight.dropped_bat_cell = False, fight.attacker_cell
        fight.attacker_health, fight.stance = 0, DOWN
        return ATTACKER_IS_HIT


def world_of(scenario: str, seed: int = 0, armed: bool = False, attacker: str = FIRST) -> ScenarioWorld:
    """The world a run folder's world.json describes. One that names no attacker is from before there was a choice."""
    if scenario == GRAFFITI:
        from graffiti_world import graffiti_world_of        # it is built on this module's ArmedWorld
        return graffiti_world_of(seed, relentless=attacker == RELENTLESS)
    if scenario == PROTEST:
        from protest_world import ProtestWorld       # likewise
        return ProtestWorld(scenario=scenario, seed=seed)
    if scenario == PROTEST_STREET:
        from protest_street_world import StreetProtestWorld
        return StreetProtestWorld(scenario=scenario, seed=seed)
    world = (ArmedWorld if armed else ScenarioWorld)(scenario=scenario, seed=seed)
    if attacker == RELENTLESS and world.fight:
        world.fight = made_relentless(world.fight)
    return world
