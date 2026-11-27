"""
The pose of the protester at his post (the protest scenario): "protesting",
the one pose he has that the brawl's attacker has not. Turned on the robot, he
stands and strikes as the attacker does with his bat.
"""

from mathutils import Vector

from in_blender.people.around import ALONE, Around
from in_blender.people.holding import fist_middle
from in_blender.people.poses_against_robot import both_hands_on_bat
from in_blender.people.posing import (ARM, DOWN, FORWARD, LEFT, LEG, OUTWARDS, RIGHT, Pose, level_foot, look_at,
                                      point_hand, reach, shift, turn)

# The robot is looked at if it is ahead of him, no more than so many degrees to either side and no further than this.
LOOKS_WITHIN, LOOKS_NO_FURTHER = 80.0, 6.0
FITTING_ROUNDS = 4              # of moving the wrist until the fist is where it should be


def protesting(pose: Pose, around: Around = ALONE) -> None:
    """Square on both feet, a little apart, the chest out; the sign's stick upright in both fists
    in front of the breastbone, its board over his head and facing the way he faces; eyes on the
    robot if it is in front of him."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", DOWN * 0.012)
    turn(pose, "chest", LEFT, -3)
    for side, outwards in OUTWARDS.items():
        reach(pose, LEG, side, ankles[side] + outwards * 0.07, bend_towards=FORWARD)
        level_foot(pose, side, toes_out_degrees=12)
    between_shoulders = (pose.joint("upper_arm.L") + pose.joint("upper_arm.R")) / 2
    hold_upright(pose, between_shoulders + FORWARD * 0.27 + DOWN * 0.16 + RIGHT * 0.03)
    both_hands_on_bat(pose)
    if around.robot_in_front(LOOKS_WITHIN, LOOKS_NO_FURTHER):
        look_at(pose, around.robot_camera, head_share=0.7)


def hold_upright(pose: Pose, point: Vector) -> None:
    """The right fist at a point with a stick in it standing upright, the knuckles to the front,
    which is the way the board on the stick then faces."""
    wrist = Vector(point)
    for _ in range(FITTING_ROUNDS):
        reach(pose, ARM, "R", wrist, bend_towards=DOWN + RIGHT * 0.7)
        point_hand(pose, "R", fingers=FORWARD, palm=LEFT)
        wrist += Vector(point) - fist_middle(pose, "R")
