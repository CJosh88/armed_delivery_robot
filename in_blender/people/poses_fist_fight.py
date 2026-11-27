"""
The poses of the graffiti scenario's man once he has turned on the robot, with
nothing in his hands but his can: "fists_up", squared up to it, and
"punches_robot", his right fist on its mast just under the camera.

Each is made for the robot standing a metre in front of him and takes the
place of its camera from what is around him (around.py), so that the fist
lands on the robot where it is.
"""

from mathutils import Vector

from in_blender.people.around import FACING_THE_ROBOT, Around
from in_blender.people.posing import (ARM, BACK, DOWN, FORWARD, LEFT, LEG, RIGHT, UP, Pose, aim_grip, curl_fingers,
                                      level_foot, look_at, reach, shift, turn, turn_palm)

LANDS_BELOW_CAMERA = 0.24       # metres: the fist meets the mast under the robot's head
FIST_SHORT_OF_MAST = 0.10       # metres from the wrist to where the knuckles touch
PUNCH_REACHES = 0.80            # metres from his shoulder at the most: a robot further off is punched at
FIST = 68                       # degrees every finger joint of a fist is bent


def fists_up(pose: Pose, around: Around = FACING_THE_ROBOT) -> None:
    """Squared up to the robot: left foot forward, knees bent, the left fist, which has the can,
    out in front of his chin and the right one back by his cheek, eyes on the camera."""
    stance(pose, hips_forward=0.0, hips_turned=-20.0, leans=6.0)
    guard_with_can(pose, ahead=0.30)
    by_cheek = pose.joint("head") + FORWARD * 0.17 + RIGHT * 0.15 + DOWN * 0.10
    reach(pose, ARM, "R", by_cheek, bend_towards=DOWN + RIGHT * 0.5)
    curl_fingers(pose, "R", FIST, thumb_degrees=25)
    look_at(pose, around.robot_camera, head_share=0.9)


def punches_robot(pose: Pose, around: Around = FACING_THE_ROBOT) -> None:
    """A straight right has landed on the robot's mast: his weight on the front foot, the right
    hip and shoulder thrown forward behind the arm, the left fist drawn back to his chin."""
    stance(pose, hips_forward=0.11, hips_turned=22.0, leans=10.0)
    guard_with_can(pose, ahead=0.16)
    shoulder = pose.joint("upper_arm.R")
    mast = Vector(around.robot_camera) + DOWN * LANDS_BELOW_CAMERA
    towards = mast - shoulder
    wrist = shoulder + towards.normalized() * min(towards.length - FIST_SHORT_OF_MAST, PUNCH_REACHES)
    reach(pose, ARM, "R", wrist, bend_towards=DOWN + RIGHT * 0.4)
    turn_palm(pose, "R", DOWN)
    curl_fingers(pose, "R", FIST, thumb_degrees=25)
    look_at(pose, around.robot_camera, head_share=0.9)


def stance(pose: Pose, hips_forward: float, hips_turned: float, leans: float) -> None:
    """A boxer's feet, left one forward, with the hips so far forward and turned to his left (degrees), the back leaning in."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", FORWARD * hips_forward + DOWN * 0.07)
    turn(pose, "pelvis", UP, hips_turned)
    for part, share in (("spine", 0.4), ("chest", 0.35), ("upper_chest", 0.25)):
        turn(pose, part, LEFT, leans * share)
        turn(pose, part, UP, 0.5 * hips_turned * share)
    reach(pose, LEG, "L", ankles["L"] + FORWARD * 0.22 + LEFT * 0.04, bend_towards=FORWARD)
    reach(pose, LEG, "R", ankles["R"] + BACK * 0.22 + RIGHT * 0.08, bend_towards=FORWARD + RIGHT * 0.4)
    level_foot(pose, "L", toes_out_degrees=6)
    level_foot(pose, "R", toes_out_degrees=35)


def guard_with_can(pose: Pose, ahead: float) -> None:
    """The left fist, with the can upright in it, so far in front of his chin."""
    before_chin = pose.joint("head") + FORWARD * ahead + LEFT * 0.11 + DOWN * 0.08
    reach(pose, ARM, "L", before_chin, bend_towards=DOWN + LEFT * 0.5)
    aim_grip(pose, "L", UP)
    curl_fingers(pose, "L", FIST, thumb_degrees=25)
