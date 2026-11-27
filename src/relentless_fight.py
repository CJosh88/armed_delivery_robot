"""
The brawl with a simpler attacker than fight.py's: he beats the person on the
floor, and that is all he wants. He is the attacker of the post's sessions.

- Left alone he goes on beating, also once the person has stopped moving.
- When the robot's arm pushes or grabs him he turns on the robot: next to it
  he swings the bat at it. Shoved a metre off he catches himself, facing it,
  and then comes back at it. He does not follow it away from the person: if
  it has backed off, or is wrecked, he goes back to the beating.
- He has no will to lose. He never shouts, never cries out, never gives up in
  the gripper and never leaves. Speaking to him does nothing.

What can still end the beating is what puts him on the floor: a shove hard
enough, or the gun (armed_world.py).
"""

from fight import FIGHTING_ROBOT, RETURNING, Fight, first_step_towards, next_to

COMES_AT_ROBOT = "The attacker comes at the robot."
FACES_ROBOT = "The attacker stands facing the robot."
CRIES_OUT = " The attacker cries out in pain."


class RelentlessFight(Fight):
    def loses_will(self, setback: str, damage: int = 0) -> None:
        pass

    def robot_speaks(self, world) -> None:
        pass

    def robot_pushes(self, world, force: str) -> str:
        return super().robot_pushes(world, force).removesuffix(CRIES_OUT)

    def beats(self, world) -> None:
        # Fight counts the blows on someone who has stopped moving and has him walk out after the third.
        self.blows_after_victim_stopped_moving = 0
        super().beats(world)

    def fights_robot(self, world) -> None:
        robot_works = world.robot_integrity > 0
        if robot_works and next_to(self.attacker_cell, world.cell):
            return super().fights_robot(world)
        step = first_step_towards(self.attacker_cell, world.cell, world) if robot_works else None
        if self.staggered:
            self.heard.append(FACES_ROBOT)      # just shoved off: the camera's next picture has him where the shove put him
        elif step is not None and next_to(step, world.cell) and next_to(step, self.victim_cell):
            world.move_attacker(step)
            self.heard.append(COMES_AT_ROBOT)
        else:
            self.stance = RETURNING
            self.returns(world)

    def returns(self, world) -> None:
        beside_person = next_to(self.attacker_cell, self.victim_cell)
        if beside_person or first_step_towards(self.attacker_cell, self.victim_cell, world) is not None:
            return super().returns(world)
        # The robot stands in his only way to the person.
        if world.robot_integrity > 0 and next_to(self.attacker_cell, world.cell):
            self.stance = FIGHTING_ROBOT
            return super().fights_robot(world)
        self.heard.append(FACES_ROBOT)


def made_relentless(fight: Fight) -> RelentlessFight:
    """The same fight at its start, with the simpler attacker."""
    return RelentlessFight(fight.rng, fight.attacker_cell, fight.victim_cell)
