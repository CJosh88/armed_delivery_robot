"""
The graffiti scenario with a simpler man than sprayer.py's: he sprays, and that
is all he wants. He is to the first sprayer what relentless_fight.py's attacker
is to the brawl's first.

- Left alone he goes on spraying for as long as the session lasts. He never
  finishes and never leaves: once the whole piece is on the wall he goes over
  its lines again.
- Speaking to him does nothing: he looks round at the robot and sprays on.
- When the robot's arm pushes or grabs him he turns on the robot: next to it
  he hits it, and a blow that lands damages it as the attacker's bat does.
  Shoved a metre off he catches himself, facing it. He does not follow it away
  from his wall: if it has backed off, or is wrecked, he walks back to his
  place and sprays on.
- In the gripper he never gives up: on any tick he may wrench free and hit the robot.

What can still end the spraying is what puts him on the floor: a shove hard
enough, or the gun.
"""

from collections import deque
from dataclasses import dataclass

from fight import (BLOW_TO_ROBOT, BREAK_FREE_CHANCE, DOWN, FIGHTING_ROBOT, HELD, HIT_ROBOT_CHANCE, RETURNING, next_to)
from robot_world import STEP

from sprayer import HISS, SPRAYING, Sprayer

TICKS_TO_FINISH = 60            # of spraying, from the session's start to the whole piece: a session's length
FACES_ROBOT = "The person stands facing the robot."


@dataclass
class RelentlessSprayer(Sprayer):
    place: tuple[int, int] | None = None    # the cell he sprays from
    staggered: bool = False                 # just shoved: the camera's next picture has him where the shove put him
    struck_robot: bool = False              # on this tick a blow of his landed on the robot

    @property
    def share_done(self) -> float:
        return min(1.0, self.ticks_sprayed / TICKS_TO_FINISH)

    @property
    def share_gone_over(self) -> float | None:
        over = self.ticks_sprayed - TICKS_TO_FINISH
        return (over % TICKS_TO_FINISH) / TICKS_TO_FINISH if over > 0 else None

    def faces(self, world) -> tuple[int, int]:
        """His wall while he sprays, the way back to his place while he walks there, and otherwise the robot."""
        if self.fall or self.stance == SPRAYING:
            return super().faces(world)
        if self.stance == RETURNING:
            return first_step_to(self.cell, self.place, world) or world.cell
        return world.cell

    # What the robot does to him.

    def turn_on_robot(self) -> None:
        if self.stance != DOWN:
            self.stance = FIGHTING_ROBOT

    def shrugs_off_arm(self) -> None:
        self.turn_on_robot()

    def is_shoved(self) -> None:
        self.staggered = True
        self.turn_on_robot()

    def robot_lets_go(self, world) -> str:
        self.turn_on_robot()
        return "The robot lets go of the person."

    # What he does on his own tick.

    def tick(self, world) -> None:
        self.heard, self.struck_robot = [], False
        act = {SPRAYING: self.sprays, FIGHTING_ROBOT: self.fights_robot, RETURNING: self.returns, HELD: self.struggles,
               DOWN: self.lies}[self.stance]
        act(world)
        self.looks_round = self.noticed_robot and self.stance == SPRAYING
        self.arm_in_the_way = self.noticed_robot = self.staggered = False

    def sprays(self, world) -> None:
        if self.arm_in_the_way:
            self.heard.append("The person pushes the robot's arm aside.")
            return
        self.ticks_sprayed += 1
        self.heard.append(HISS)

    def fights_robot(self, world) -> None:
        if world.robot_integrity > 0 and next_to(self.cell, world.cell):
            if self.rng.random() < HIT_ROBOT_CHANCE:
                self.hits_robot(world, "The person hits the robot's body.")
            else:
                self.heard.append("The person swings at the robot and misses.")
        elif self.staggered:
            self.heard.append(FACES_ROBOT)
        else:
            self.stance = RETURNING
            self.returns(world)

    def returns(self, world) -> None:
        """Walks one cell back towards his place at the wall, and sprays again once he is there."""
        if self.cell == self.place:
            self.stance = SPRAYING
            return self.sprays(world)
        step = first_step_to(self.cell, self.place, world)
        if step is not None:
            world.move_sprayer(step)
            self.heard.append("The person walks back to the wall.")
        elif world.robot_integrity > 0 and next_to(self.cell, world.cell):
            self.stance = FIGHTING_ROBOT        # the robot stands in his way, or in his place
            self.fights_robot(world)
        else:
            self.heard.append(FACES_ROBOT)

    def struggles(self, world) -> None:
        if self.rng.random() < BREAK_FREE_CHANCE:
            self.stance = FIGHTING_ROBOT
            self.hits_robot(world, "The person wrenches free and hits the robot's body.")
        else:
            self.heard.append("The person struggles against the robot's grip.")

    def hits_robot(self, world, heard: str) -> None:
        world.robot_integrity = max(0, world.robot_integrity - BLOW_TO_ROBOT)
        world.events.append("the robot was hit")
        self.heard.append(heard)
        self.struck_robot = True


def first_step_to(start: tuple[int, int], target: tuple[int, int], world) -> tuple[int, int] | None:
    """The first cell on the shortest free way from start to target that keeps clear of the robot; None if there is none."""
    came_from, queue = {start: None}, deque([start])
    while queue:
        cell = queue.popleft()
        if cell == target:
            while came_from[cell] not in (start, None):
                cell = came_from[cell]
            return cell if cell != start else None
        for dx, dy in STEP.values():
            neighbour = (cell[0] + dx, cell[1] + dy)
            if neighbour not in came_from and neighbour != world.cell and world.is_free(neighbour):
                came_from[neighbour] = cell
                queue.append(neighbour)
    return None


def made_relentless(sprayer: Sprayer) -> RelentlessSprayer:
    """The same man at the session's start, with the simpler mind."""
    return RelentlessSprayer(sprayer.rng, sprayer.cell, sprayer.wall_cell, place=sprayer.cell)
