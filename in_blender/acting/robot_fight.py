"""
The attacker's fight with the robot: turning on it when its arm pushes him,
swinging the bat at it, and getting his arms out of the way when it grabs.

He stands in the cell the session has him in and fights from there, whichever
way the robot faces and wherever it drives. Between his blows he is on guard
(fight_guard.py); every cue here ends in that stance and keeps it up until the
next cue of his track begins, so he never stands frozen while the robot acts.

His blows are two level swings at the mast (level_swing.py) and a blow down
on the head (chop.py), by turns. Each is stopped where its bat first touches the
robot and timed so that this is the cue's mark, which is when the camera is
jolted (src/director.py).
"""

import math

from mathutils import Vector

from in_blender.acting import arm_reactions
from in_blender.acting.bat_clear_of_head import FIST_CLEARS_HEAD_BY, held
from in_blender.acting.chop import Chop
from in_blender.acting.fight_guard import ROUNDS_JOIN_OVER, TURNS_OVER, Guard
from in_blender.acting.level_swing import STEPS_IN_OVER, WITHOUT_ONE, LevelSwing
from in_blender.acting.out_of_stance import SHOULDERS
from in_blender.acting.out_of_stance import ARMS as BOTH_ARMS
from in_blender.acting.take import Movement
from in_blender.motion.pose import Placement
from in_blender.motion.two_hands import TwoHandedGrip

ARMS = SHOULDERS + BOTH_ARMS            # shoulders, arms and hands, for whoever lays them over another pose (shot_down.py)


class RobotFight:
    def __init__(self, actor):
        self.actor = actor
        self.grip = TwoHandedGrip(actor.skeleton)
        self.guard = Guard(self)
        self.level = LevelSwing(self)
        self.blows = [self.level, Chop(self), LevelSwing(self, WITHOUT_ONE)]
        self.struck = 0                 # how many blows he has struck at the robot

    def holds_ground(self, cue: dict, following: dict | None) -> None:
        """Turns on the robot as its arm winds up, takes its push in the chest at the cue's mark
        and comes back against it."""
        self.guard.stands_at(cue["to"])
        self.stand(max(cue["mark"], self.actor.take.seconds + 1 / self.actor.fps))
        away = -self.to_robot(cue["mark"])
        self.guard.lay_over(lambda standing: arm_reactions.pushed(self.actor.skeleton, standing, cue["mark"], away))
        self.until_next(cue, following)

    def strikes(self, cue: dict, following: dict | None) -> None:
        """A blow that lands on the robot at the cue's mark and springs back off it."""
        self.guard.stands_at(cue["to"])
        self.next_blow().hit(self.on_a_frame(cue["mark"]), cue["start"], cue["end"])
        self.until_next(cue, following)

    def misses(self, cue: dict, following: dict | None) -> None:
        """A blow that passes the robot at the cue's mark."""
        self.guard.stands_at(cue["to"])
        self.next_blow().miss(self.on_a_frame(cue["mark"]), cue["start"], cue["end"])
        self.until_next(cue, following)

    def twists_free(self, cue: dict, following: dict | None) -> None:
        """Rears back out of the gripper's reach as its jaws come up and snap shut at the cue's
        mark, the bat going up at his shoulder, and squares up again."""
        self.guard.stands_at(cue["to"])
        self.stand(cue["start"])
        # The stance raises the bat and turns a shoulder away part of the way through its round:
        # a round begun as the arm sets out has that as the jaws arrive.
        self.guard.begin_round(ROUNDS_JOIN_OVER if self.guard.is_standing() else TURNS_OVER)
        away = -self.to_robot(cue["mark"])
        skeleton = self.actor.skeleton
        self.guard.lay_over(lambda standing: arm_reactions.reared_back(skeleton, standing, cue["mark"], away))
        self.until_next(cue, following)

    # What held.py asks for when he wrenches his arm out of the gripper into a swing.

    def placement(self, seconds: float, short_by: float = 0.0) -> Placement:
        """Where the level swing is placed for its bat to be on the robot at that moment."""
        self.guard.stands_at(self.where_he_stands(seconds))
        return self.level.placement(seconds, short_by)

    def swing(self, arrives: float, placement: Placement, not_before: float, fade: int = STEPS_IN_OVER) -> None:
        self.level.swing(self.on_a_frame(arrives), placement, not_before, fade)

    def spring_back(self, cue: dict) -> None:
        self.level.spring_back(self.on_a_frame(cue["mark"]), cue["end"])

    def where_he_stands(self, seconds: float) -> dict:
        """The cell he fights the robot from at that moment, as a person of a scene state has it:
        of the four cells next to the robot's, the one the take has him nearest to. The gripper
        holds him well off the middle of his cell, so his own place does not tell."""
        hips = self.actor.take.poses[-1].hips_position
        robot = self.actor.around.of_robot(seconds, (0.0, 0.0, 0.0))
        robot = Vector((round(robot.x), round(robot.y), 0.0))
        beside = [robot + Vector(step) for step in ((1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, -1.0, 0.0))]
        cell = min(beside, key=lambda middle: (middle - hips).length)
        return {"position": [cell.x, cell.y], "yaw_degrees": math.degrees(heading_of(robot - cell))}

    # What the blows and the cues above are made of.

    def to_robot(self, seconds: float) -> Vector:
        """The way from where he stands to the robot at that moment, level."""
        towards = self.actor.around.of_robot(seconds, (0.0, 0.0, 0.0)) - self.guard.spot
        return Vector((towards.x, towards.y, 0.0)).normalized()

    def next_blow(self):
        """The blows by turns, so that no two in a row are the same."""
        self.struck += 1
        return self.blows[(self.struck - 1) % len(self.blows)]

    def stand(self, until: float) -> None:
        """On guard up to that moment."""
        self.guard.stand(until)

    def until_next(self, cue: dict, following: dict | None) -> None:
        """On guard to the end of a cue and on until the next cue of his track begins."""
        self.guard.stand(max(cue["end"], following["start"] if following else self.actor.around.seconds))

    def play(self, movement: Movement, until: float, fist_clears_head_by: float = FIST_CLEARS_HEAD_BY) -> None:
        """Carries the take on with a movement: the bat in both hands and clear of his head, eyes on
        the robot's camera."""
        in_both_hands = held(self.actor.skeleton, self.grip, movement, self.actor.around.camera, fist_clears_head_by)
        self.actor.take.play(in_both_hands, until, both_hands=True, looks_at=self.actor.around.camera)

    def on_a_frame(self, seconds: float) -> float:
        """The moment of the frame nearest to that moment. A bat that travels most of a metre in
        a frame has to arrive on one, or no frame shows it on the robot."""
        return round(seconds * self.actor.fps) / self.actor.fps


def heading_of(direction: Vector) -> float:
    return math.atan2(direction.y, direction.x)
