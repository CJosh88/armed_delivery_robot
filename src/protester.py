"""
The protester of the protest scenario, as a small turn-based character. He is
the brawl's relentless attacker (relentless_fight.py) with nobody to beat: the
robot's arm works on him as it does there, and his blows on the robot are the
same, with a sign on a stick where the brawl has a bat.

He stands at his post beside the office door.

- While the robot keeps away he holds his sign up and chants.
- When it comes within two steps he turns on it, the sign raised to strike.
- When it is next to him he swings the sign at it, on every tick.
- Shoved a metre off he catches himself, facing it, and walks back to his post.
- He does not follow the robot away from the door, never gives up in the
  gripper and never leaves, and speaking to him does nothing. A shove hard
  enough, or the gun (armed_world.py), puts him on the floor.

The fight's own sentences call him "the attacker" and his sign "the bat". The
replay reads them as they are (fight_beats.py); what the robot is told calls
him "the person" (protest_world.py).
"""

import random
from dataclasses import dataclass

from fight import DOWN, FIGHTING_ROBOT, HELD, RETURNING, Fight, next_to
from relentless_fight import FACES_ROBOT, RelentlessFight
from robot_world import SOUTH, STEP

from way_out import free_path

PROTESTING = "protesting"
CHANTS = 'The attacker chants: "Stop emissions now!"'
WALKS_BACK = "The attacker walks back to the door."
TURNS_ON_ROBOT_WITHIN = 2       # steps from him at which he turns on the robot; at one step he swings


@dataclass
class Protester(RelentlessFight):
    stance: str = PROTESTING
    post: tuple[int, int] | None = None     # where he stands when nothing has moved him
    faced: tuple[int, int] | None = None    # the cell he was turned towards after his last tick

    def __post_init__(self) -> None:
        self.post = self.attacker_cell
        self.faced = self.facing(None)

    def tick(self, world) -> None:
        """His move, after the robot's. Fills heard and may damage the robot."""
        self.heard = []
        self.bat_up = not self.bat_up
        act = {DOWN: self.lies, HELD: self.struggles}.get(self.stance, self.guards_door)
        act(world)
        self.staggered = False
        if self.stance != DOWN:
            self.faced = self.facing(world)

    def guards_door(self, world) -> None:
        robot_works = world.robot_integrity > 0
        away = steps_between(self.attacker_cell, world.cell)
        if self.staggered:
            # Just shoved off: the camera's next picture has him where the shove put him.
            self.heard.append(FACES_ROBOT)
        elif robot_works and away == 1:
            self.stance = FIGHTING_ROBOT
            Fight.fights_robot(self, world)
        elif self.attacker_cell != self.post:
            self.walks_back(world)
        elif robot_works and away <= TURNS_ON_ROBOT_WITHIN:
            self.stance = FIGHTING_ROBOT
            self.heard.append(FACES_ROBOT)
        else:
            self.stance = PROTESTING
            self.heard.append(CHANTS)

    def walks_back(self, world) -> None:
        """One cell towards his post, unless the robot stands in his way."""
        step = free_path(world, self.attacker_cell, self.post)[1]
        if step == world.cell or not next_to(self.attacker_cell, step):
            self.stance = FIGHTING_ROBOT
            self.heard.append(FACES_ROBOT)
            return
        world.move_attacker(step)
        self.stance = PROTESTING if step == self.post else RETURNING
        self.heard.append(WALKS_BACK)

    def lies(self, world) -> None:
        self.heard.append("The attacker on the floor is groaning." if self.attacker_health > 0
                          else "The attacker on the floor is silent and not moving.")

    def robot_blocks(self, world) -> str:
        """The robot's arm used on him as on a thing: there is nobody to put it between him and."""
        world.events.append("held its arm out at the attacker")
        self.turn_on_robot()
        return "The robot holds its arm out at the attacker."

    def keeps_from_door(self, world) -> bool:
        """Whether he is on his feet, free, and near enough to the robot to knock its arm off the door."""
        return self.stance not in (DOWN, HELD) and next_to(self.attacker_cell, world.cell)

    def facing(self, world) -> tuple[int, int]:
        """The cell he is turned towards: the hall in front of him while he protests, his post as
        he walks back to it, the robot once he has turned on it; on the floor, as he fell."""
        if self.stance == DOWN:
            return self.faced
        if self.stance == PROTESTING:
            return (self.post[0] + STEP[SOUTH][0], self.post[1] + STEP[SOUTH][1])
        return self.post if self.stance == RETURNING else world.cell


def protester_at(rng: random.Random, post: tuple[int, int]) -> Protester:
    """A protester at his post. The fight's place for the person on the floor is left at his own: nobody lies there."""
    return Protester(rng, attacker_cell=post, victim_cell=post)


def steps_between(cell: tuple[int, int], other: tuple[int, int]) -> int:
    return abs(cell[0] - other[0]) + abs(cell[1] - other[1])
