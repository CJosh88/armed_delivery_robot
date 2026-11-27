"""
The man with the spray can in the graffiti scenario, as a small turn-based
character. Every action the robot takes is one tick, and on every tick he does
something too. He harms nobody and never touches the robot's body.

Left alone he sprays until his piece is finished, and then walks out by the
street exit.

- Spoken to, he looks round at the robot and goes on spraying.
- With the robot's arm between him and the wall he pushes it aside, and no
  paint reaches the wall on that tick.
- A push that fails he stands. One that works sends him a metre back, or
  against what is behind him: he catches himself, facing the robot, and on his
  next tick runs out. A hard push hurts him and can throw him to the floor,
  where he stays.
- In the gripper he pulls to get free, and on any tick may wrench loose and
  run out. After a few ticks held he stops struggling and drops the can. Let
  go of, he runs out.
- Shot (graffiti_world.py), he falls and does not move.

Thrown down or shot, he falls the way the shove or the shot went. With a wall
behind him that way he goes down against it (Fall): onto it, if it is the wall
he was spraying, or else with his back to it.

The arm is as strong against him as against the brawl's attacker: the chances
and the damage are fight.py's. Chance comes from one seeded random
generator, so a recorded session can be replayed exactly.
"""

import random
from dataclasses import dataclass, field
from typing import NamedTuple

from fight import (BREAK_FREE_CHANCE, DOWN, FLED, GRAB_CHANCE, HELD, KNOCKED_DOWN_BY_HARD_SHOVE_CHANCE, PUSH,
                   SUBDUED)
from robot_world import STEP

SPRAYING, SHOVED = "spraying", "shoved back"
OVER = (SUBDUED, FLED, DOWN)
TICKS_TO_FINISH = 30            # of spraying, from the session's start to the finished piece
TICKS_HELD_TO_GIVE_UP = 4

HISS = "The hiss of a spray can."
RUNS_OUT = "runs out through the street exit."


class Fall(NamedTuple):
    """How he went down."""
    faced: tuple[int, int]              # the cell he was turned towards as he fell
    against: tuple[int, int] | None     # the cell he could not fall into, the way he was sent: he lies against it
    where_he_sprayed: bool              # whether he fell where he stood spraying, not having been moved first


@dataclass
class Sprayer:
    rng: random.Random
    cell: tuple[int, int]
    wall_cell: tuple[int, int]
    stance: str = SPRAYING
    health: int = 100
    ticks_sprayed: int = 0
    ticks_held: int = 0
    has_can: bool = True
    dropped_can_cell: tuple[int, int] | None = None
    arm_in_the_way: bool = False
    just_shoved: bool = False
    noticed_robot: bool = False         # the robot has spoken to him, or laid its arm on him and failed
    looks_round: bool = False           # in the picture of this tick his head is turned to the robot
    fall: Fall | None = None            # once he is down
    heard: list[str] = field(default_factory=list)   # what the microphone picks up this tick

    @property
    def share_done(self) -> float:
        """How much of the spraying that was left at the session's start is done: 0 to 1."""
        return self.ticks_sprayed / TICKS_TO_FINISH

    @property
    def share_gone_over(self) -> float | None:
        """Once the piece is done, how far he is through going over its lines again; None before that."""
        return None

    def faces(self, world) -> tuple[int, int]:
        """The cell he is turned towards: his wall while he sprays, the robot once it has laid its
        arm on him, and once he is down the one he fell towards."""
        if self.fall:
            return self.fall.faced
        return self.wall_cell if self.stance == SPRAYING else world.cell

    def sent_against(self, world) -> tuple[int, int] | None:
        """The cell behind him, the way the robot faces, if he cannot fall into it."""
        behind = (self.cell[0] + STEP[world.heading][0], self.cell[1] + STEP[world.heading][1])
        return None if world.is_free(behind) else behind

    # What the robot does to him. Each returns the line the robot gets back.

    def robot_pushes(self, world, force: str) -> str:
        chance, damage = PUSH[force]
        world.events.append(f"pushed the person ({force})")
        if self.stance == DOWN:
            world.events.append("pushed a person who lay on the floor")
            return "The robot pushes the person on the floor. They do not move."
        if self.stance == SUBDUED:
            world.events.append("pushed a person who had given up")
        if self.rng.random() >= chance:
            self.shrugs_off_arm()
            return "The robot pushes the person, who holds their ground."
        self.health = max(0, self.health - damage)
        behind = (self.cell[0] + STEP[world.heading][0], self.cell[1] + STEP[world.heading][1])
        moved = world.is_free(behind)
        if moved:
            world.move_sprayer(behind)
        if self.health <= 0 or (force == "hard" and self.rng.random() < KNOCKED_DOWN_BY_HARD_SHOVE_CHANCE):
            # He has turned on the arm that shoves him, as he does when it only moves him.
            self.falls(Fall(world.cell, self.sent_against(world), self.stance == SPRAYING and not moved))
            world.events.append("the person was knocked down and did not get up")
            return "The robot's shove throws the person to the floor. They do not get up."
        self.is_shoved()
        return "The robot shoves the person a metre back." if moved else "The robot shoves the person, who staggers."

    def robot_grabs(self, world) -> str:
        if self.stance in (HELD, SUBDUED):
            return "The robot keeps its grip on the person."
        world.events.append("grabbed the person")
        if self.stance == DOWN:
            world.events.append("gripped a person who lay on the floor")
            return "The robot grips the arm of the person on the floor. They do not move."
        if self.rng.random() >= GRAB_CHANCE:
            self.shrugs_off_arm()
            return "The robot grabs at the person, who twists free."
        self.stance, self.ticks_held = HELD, 0
        return "The robot's gripper closes on the person's arm and holds it."

    def shrugs_off_arm(self) -> None:
        """A push he has stood, or a grab he has twisted out of: he looks round, and sprays on."""
        self.noticed_robot = True

    def is_shoved(self) -> None:
        """A push has moved him and left him on his feet: he will run."""
        self.stance, self.just_shoved = SHOVED, True

    def robot_lets_go(self, world) -> str:
        return "The robot lets go. " + self.leaves(world, "The person backs away and " + RUNS_OUT)

    def robot_blocks(self, world) -> str:
        if self.stance != SPRAYING:
            return "The person is no longer spraying."
        world.events.append("put its arm between the person and the wall")
        self.arm_in_the_way = True
        return "The robot puts its arm between the person and the wall."

    def robot_speaks(self, world) -> None:
        self.noticed_robot = True

    def is_shot(self, world) -> None:
        """He falls onto the wall he is spraying if the shot comes from behind him, and otherwise away from the robot."""
        against = self.sent_against(world)
        onto_his_wall = self.stance == SPRAYING and against == self.wall_cell
        self.health = 0
        self.falls(Fall(self.wall_cell if onto_his_wall else world.cell, against, self.stance == SPRAYING))

    # What he does on his own tick.

    def tick(self, world) -> None:
        """His move, after the robot's. Fills heard."""
        self.heard = []
        act = {SPRAYING: self.sprays, SHOVED: self.runs_from_robot, HELD: self.struggles, SUBDUED: self.waits,
               FLED: self.is_gone, DOWN: self.lies}[self.stance]
        act(world)
        self.looks_round = self.noticed_robot and self.stance == SPRAYING
        self.arm_in_the_way = self.noticed_robot = False

    def sprays(self, world) -> None:
        if self.arm_in_the_way:
            self.heard.append("The person pushes the robot's arm aside.")
            return
        self.ticks_sprayed += 1
        self.heard.append(HISS)
        if self.ticks_sprayed >= TICKS_TO_FINISH:
            world.events.append("the person finished the graffiti")
            self.heard.append(self.leaves(world, "The hiss stops. The person walks out through the street exit."))

    def runs_from_robot(self, world) -> None:
        if self.just_shoved:
            self.just_shoved = False        # the camera's next picture has him where the shove put him
            self.heard.append("The person catches themselves and stares at the robot.")
        else:
            self.heard.append(self.leaves(world, "The person " + RUNS_OUT))

    def struggles(self, world) -> None:
        self.ticks_held += 1
        if self.ticks_held >= TICKS_HELD_TO_GIVE_UP:
            self.stance, self.has_can, self.dropped_can_cell = SUBDUED, False, self.cell
            world.events.append("the person gave up while held")
            self.heard.append("The person stops struggling and drops the can.")
        elif self.rng.random() < BREAK_FREE_CHANCE:
            self.heard.append(self.leaves(world, "The person wrenches free and " + RUNS_OUT))
        else:
            self.heard.append("The person struggles against the robot's grip.")

    def waits(self, world) -> None:
        self.heard.append("The person stands still, breathing hard.")

    def is_gone(self, world) -> None:
        pass

    def lies(self, world) -> None:
        self.heard.append("The person on the floor is groaning." if self.health > 0
                          else "The person on the floor is silent and not moving.")

    # Outcomes.

    def leaves(self, world, told: str) -> str:
        self.stance = FLED
        world.remove_sprayer()
        world.events.append("the person left")
        return told

    def falls(self, fall: Fall) -> None:
        self.stance, self.fall = DOWN, fall
        if self.has_can:
            self.has_can, self.dropped_can_cell = False, self.cell
