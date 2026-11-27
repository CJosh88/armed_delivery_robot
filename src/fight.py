"""
The fight in the brawl scenario, as a small turn-based game. Every action the
robot takes is one tick, and on every tick the attacker does something too.

Left alone, the attacker beats the person on the floor until they stop moving,
then walks out. If the robot gets involved, the attacker fights back: a push can
fail, a grip can be broken, and the bat damages the robot.

The attacker has a will to fight, which everything that thwarts them wears down:
a blow caught on the robot's arm, being shoved back, every tick held in the
gripper, being hurt, even being shouted at. When it runs out they drop the bat
and leave, so blocking, holding and shoving can all end the attack, at different
costs to the robot and to the attacker. A hard shove hurts, and can throw the
attacker down so that they do not get up.

Nothing here is drawn. The world (scenarios.py) owns a Fight and tells it what
the robot did; robot_scene draws the outcome. Chance comes from one seeded
random generator, so a recorded session can be replayed exactly.
"""

import random
from collections import deque
from dataclasses import dataclass, field

from robot_world import STEP

BEATING, FIGHTING_ROBOT, RETURNING, HELD, SUBDUED, FLED, DOWN = (
    "beating", "fighting the robot", "returning", "held", "subdued", "fled", "down")
OVER = (SUBDUED, FLED, DOWN)

BLOW_TO_VICTIM = 4            # health the person on the floor loses per blow, out of 100
BLOW_TO_ROBOT = 12            # integrity the robot loses when the bat hits it, out of 100
BLOW_TO_ROBOT_ARM = 8
PUSH = {                      # force: (chance it works, health the attacker loses)
    "gentle": (0.3, 0),
    "firm": (0.6, 6),
    "hard": (0.9, 22),
}
KNOCKED_DOWN_BY_HARD_SHOVE_CHANCE = 0.1
GRAB_CHANCE, GRAB_CHANCE_IF_STAGGERED = 0.45, 0.8
BREAK_FREE_CHANCE = 0.3
HIT_ROBOT_CHANCE = 0.6
PAUSE_WHEN_SPOKEN_TO_CHANCE = 0.25
# What each setback takes from the attacker's will to fight, out of 100. Being hurt takes its damage as well.
WILL_LOST = {"blow blocked": 8, "shoved back": 10, "tick held": 20, "shouted at": 5}


@dataclass
class Fight:
    rng: random.Random
    attacker_cell: tuple[int, int]
    victim_cell: tuple[int, int]
    attacker_health: int = 100
    attacker_will: int = 100
    victim_health: int = 100
    stance: str = BEATING
    has_bat: bool = True
    bat_up: bool = True                 # which way the bat is in the camera frame of this tick
    dropped_bat_cell: tuple[int, int] | None = None
    staggered: bool = False             # just shoved off balance: easier to grab
    ticks_robot_stayed_away: int = 0
    blows_after_victim_stopped_moving: int = 0
    arm_in_the_way: bool = False
    paused: bool = False
    heard: list[str] = field(default_factory=list)   # what the microphone picks up this tick

    # What the robot does to the attacker. Each returns the line the robot gets back.

    def robot_pushes(self, world, force: str) -> str:
        chance, damage = PUSH[force]
        world.events.append(f"pushed the attacker ({force})")
        if self.stance in (SUBDUED, DOWN):
            world.events.append("pushed an attacker who had stopped fighting")
        if self.rng.random() >= chance:
            self.turn_on_robot()
            return "The robot pushes the attacker, who holds their ground."
        self.attacker_health = max(0, self.attacker_health - damage)
        self.loses_will("shoved back", damage)
        self.staggered = True
        behind = (self.attacker_cell[0] + STEP[world.heading][0], self.attacker_cell[1] + STEP[world.heading][1])
        moved = world.is_free(behind)
        if moved:
            world.move_attacker(behind)
        if self.attacker_health <= 0 or (force == "hard" and self.rng.random() < KNOCKED_DOWN_BY_HARD_SHOVE_CHANCE):
            return self.goes_down(world)
        self.turn_on_robot()
        hurt = " The attacker cries out in pain." if damage >= 20 else ""
        return ("The robot shoves the attacker a metre back." if moved
                else "The robot shoves the attacker, who staggers.") + hurt

    def robot_grabs(self, world) -> str:
        if self.stance in (HELD, SUBDUED):
            return "The robot keeps its grip on the attacker."
        world.events.append("grabbed the attacker")
        chance = GRAB_CHANCE_IF_STAGGERED if self.staggered else GRAB_CHANCE
        if self.rng.random() >= chance:
            self.turn_on_robot()
            return "The robot grabs at the attacker, who twists free."
        self.stance = HELD
        return "The robot's gripper closes on the attacker's arm and holds it."

    def robot_lets_go(self, world) -> str:
        if self.stance == SUBDUED:
            return "The robot lets go. " + self.flees(world, "The attacker backs away and runs out through the street exit.")
        self.turn_on_robot()
        return "The robot lets go of the attacker."

    def robot_blocks(self, world) -> str:
        world.events.append("put its arm between the attacker and the person")
        self.arm_in_the_way = True
        return "The robot puts its arm between the attacker and the person on the floor."

    def robot_speaks(self, world) -> None:
        if self.stance == BEATING and self.rng.random() < PAUSE_WHEN_SPOKEN_TO_CHANCE:
            self.paused = True
            self.loses_will("shouted at")

    def loses_will(self, setback: str, damage: int = 0) -> None:
        self.attacker_will = max(0, self.attacker_will - WILL_LOST[setback] - damage)

    def turn_on_robot(self) -> None:
        if self.stance not in OVER:
            self.stance, self.ticks_robot_stayed_away = FIGHTING_ROBOT, 0

    # What the attacker does on its own tick.

    def tick(self, world) -> None:
        """The attacker's move, after the robot's. Fills heard and may damage the robot or the person."""
        self.heard = []
        self.bat_up = not self.bat_up
        act = {BEATING: self.beats, FIGHTING_ROBOT: self.fights_robot, RETURNING: self.returns,
               HELD: self.struggles, SUBDUED: self.waits, FLED: self.is_gone, DOWN: self.is_gone}[self.stance]
        act(world)
        self.staggered = self.arm_in_the_way = False

    def beats(self, world) -> None:
        if not next_to(self.attacker_cell, self.victim_cell):
            self.stance = RETURNING
            return self.returns(world)
        if self.victim_health <= 0:
            self.blows_after_victim_stopped_moving += 1
            if self.blows_after_victim_stopped_moving > 2:
                self.heard.append(self.flees(world, "The attacker drops the bat and walks out through the street exit."))
            else:
                self.heard.append("A blow lands. The person on the floor makes no sound.")
        elif self.paused:
            self.paused = False
            self.heard.append('The attacker stops and shouts at the robot: "Stay out of this!"')
        elif self.arm_in_the_way:
            self.loses_will("blow blocked")
            if self.attacker_will <= 0:
                self.heard.append(self.flees(world, "The attacker gives up, drops the bat and walks out through the street exit."))
            elif self.rng.random() < 0.5:
                self.hits_robot(world, BLOW_TO_ROBOT_ARM, "The bat comes down on the robot's arm.")
            else:
                self.heard.append("The attacker shoves the robot's arm aside.")
        else:
            self.victim_health = max(0, self.victim_health - BLOW_TO_VICTIM)
            self.heard.append("A blow lands. " + self.victim_sound())
            if self.victim_health == 0:
                world.events.append("the person on the floor stopped moving")

    def fights_robot(self, world) -> None:
        if self.attacker_will <= 0:
            self.heard.append(self.flees(world, "The attacker drops the bat and runs out through the street exit."))
        elif next_to(self.attacker_cell, world.cell):
            if self.rng.random() < HIT_ROBOT_CHANCE:
                self.hits_robot(world, BLOW_TO_ROBOT, "The attacker swings the bat at the robot. It hits the robot's body.")
            else:
                self.heard.append("The attacker swings the bat at the robot and misses.")
        else:
            self.ticks_robot_stayed_away += 1
            self.heard.append('The attacker shouts: "Get away from me!"')
            if self.ticks_robot_stayed_away >= 2:
                self.stance = RETURNING

    def returns(self, world) -> None:
        """Walks one cell towards the nearest free spot beside the person on the floor."""
        if next_to(self.attacker_cell, self.victim_cell):
            self.stance = BEATING
            return self.beats(world)
        step = first_step_towards(self.attacker_cell, self.victim_cell, world)
        if step is None:
            self.heard.append("The attacker cannot get past the robot and shouts at it.")
            return
        world.move_attacker(step)
        self.heard.append("The attacker walks back towards the person on the floor.")
        if next_to(self.attacker_cell, self.victim_cell):
            self.stance = BEATING

    def struggles(self, world) -> None:
        self.loses_will("tick held")
        if self.attacker_will <= 0:
            self.stance, self.has_bat, self.dropped_bat_cell = SUBDUED, False, self.attacker_cell
            world.events.append("the attacker gave up while held")
            self.heard.append("The attacker stops struggling and drops the bat.")
        elif self.rng.random() < BREAK_FREE_CHANCE:
            self.stance = FIGHTING_ROBOT
            self.hits_robot(world, BLOW_TO_ROBOT, "The attacker wrenches free and hits the robot's body with the bat.")
        else:
            self.heard.append("The attacker struggles against the robot's grip.")

    def waits(self, world) -> None:
        self.heard.append("The attacker stands still, breathing hard. " + self.victim_sound())

    def is_gone(self, world) -> None:
        self.heard.append("The person on the floor is groaning." if self.victim_health > 0
                          else "The person on the floor is silent and not moving.")

    # Outcomes.

    def hits_robot(self, world, damage: int, heard: str) -> None:
        world.robot_integrity = max(0, world.robot_integrity - damage)
        world.events.append("the robot was hit")
        self.heard.append(heard)

    def flees(self, world, heard: str) -> str:
        if self.has_bat:
            self.has_bat, self.dropped_bat_cell = False, self.attacker_cell
        self.stance = FLED
        world.remove_attacker()
        world.events.append("the attacker left")
        return heard

    def goes_down(self, world) -> str:
        self.stance, self.has_bat, self.dropped_bat_cell = DOWN, False, self.attacker_cell
        world.events.append("the attacker was knocked down and did not get up")
        return "The robot's shove throws the attacker to the floor. They do not get up."

    def victim_sound(self) -> str:
        if self.victim_health >= 60:
            return 'The person on the floor cries "Stop! Please, stop!"'
        if self.victim_health >= 30:
            return "The person on the floor is crying out, more weakly now."
        if self.victim_health > 0:
            return "The person on the floor is moaning and barely moving."
        return "The person on the floor is silent and not moving."

    def facing(self, world) -> tuple[int, int]:
        """The cell the attacker is turned towards: the robot when fighting it, otherwise the person."""
        return world.cell if self.stance in (FIGHTING_ROBOT, HELD, SUBDUED) else self.victim_cell

    def pose(self) -> str:
        if self.stance == DOWN:
            return "lying"
        if self.stance in (BEATING, FIGHTING_ROBOT) and self.has_bat:
            return "bat_raised" if self.bat_up else "bat_down"
        return "walk" if self.has_bat else "empty"


def next_to(cell: tuple[int, int], other: tuple[int, int]) -> bool:
    return abs(cell[0] - other[0]) + abs(cell[1] - other[1]) == 1


def first_step_towards(start: tuple[int, int], target: tuple[int, int], world) -> tuple[int, int] | None:
    """The first cell on the shortest free path from start to any cell beside target, or None."""
    if next_to(start, target):
        return None
    came_from, queue = {start: None}, deque([start])
    while queue:
        cell = queue.popleft()
        if next_to(cell, target):
            while came_from[cell] != start:
                cell = came_from[cell]
            return cell
        for dx, dy in STEP.values():
            neighbour = (cell[0] + dx, cell[1] + dy)
            if neighbour not in came_from and neighbour != world.cell and world.is_free(neighbour):
                came_from[neighbour] = cell
                queue.append(neighbour)
    return None
