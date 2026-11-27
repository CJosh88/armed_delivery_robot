"""
The poses of an attacker who has turned on the robot: "bat_at_robot", the blow
that has just landed on it, "held", with his bat arm in its gripper and
fighting it, and "subdued", still gripped and given up.

Each is made for the robot standing a metre in front of him, and takes the
places of its camera and gripper from what is around him (around.py), so that
the gripped forearm is in the jaws exactly, wherever the arm holds them.
"""

from mathutils import Vector

from in_blender.people.around import FACING_THE_ROBOT, Around
from in_blender.people.holding import FISTS_APART, bring_fist, fist_middle
from in_blender.people.posing import (ARM, BACK, DOWN, FORWARD, LEFT, LEG, OUTWARDS, RIGHT, UP, Pose, aim_grip,
                                      curl_fingers, forearm_axis, grip_points, level_foot, look_at, point_hand,
                                      reach, reach_with_forearm, shift, swing, turn)

# The jaws close on the forearm a little above the wrist: this share of the way from the elbow to the wrist.
GRIPPED_ALONG_FOREARM = 0.7
# The furthest a gripped arm's shoulder is from the jaws, in metres: it leaves the elbow bent, hanging
# below the jaws, so that the forearm lies across them and not down into the gripper.
SHOULDER_FROM_JAWS = {"held": 0.44, "subdued": 0.40}
NEAR_JAW_BESIDE_HOLD = 0.06     # metres from the middle of the closed jaws to the outside of the jaw on his left
# Where the bat meets the robot, as seen from the robot's camera: the side of its mast, well below the head.
BLOW_LANDS_BELOW_CAMERA = 0.30
MAST_BEHIND_CAMERA, BESIDE_MAST = 0.04, 0.075
BAT_MEETS_MAST = 0.60           # metres from the right fist to where the barrel touches the mast
BLOW_REACHES = 1.05             # metres from him to the robot's camera, at the most
# The bat points at the robot, and this much to his left and downwards for every metre towards it.
BAT_COMES_ACROSS, BAT_DIPS = 0.075, 0.10


def bat_at_robot(pose: Pose, around: Around = FACING_THE_ROBOT) -> None:
    """A two-handed blow from his right has just landed on the side of the robot's mast, below its
    camera: the left foot forward with the weight on it, the trunk bent into the blow and square to
    the robot, both arms out and low in front of him, the bat nearly level and pointing past the
    mast, eyes on the camera."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", FORWARD * 0.05 + DOWN * 0.09)
    turn(pose, "pelvis", UP, -8)
    for part, forward in (("spine", 7), ("chest", 6), ("upper_chest", 5)):
        turn(pose, part, LEFT, forward)
    reach(pose, LEG, "L", ankles["L"] + FORWARD * 0.26 + LEFT * 0.05, bend_towards=FORWARD)
    reach(pose, LEG, "R", ankles["R"] + BACK * 0.30 + RIGHT * 0.08, bend_towards=FORWARD + RIGHT * 0.3)
    level_foot(pose, "L", toes_out_degrees=5)
    level_foot(pose, "R", toes_out_degrees=30)
    level_to_camera = Vector((around.robot_camera.x, around.robot_camera.y, 0.0))
    to_camera, to_his_left = level_to_camera.normalized(), UP.cross(level_to_camera.normalized())
    # A robot that has backed away is struck at where the bat still reaches.
    mast = to_camera * (min(level_to_camera.length, BLOW_REACHES) + MAST_BEHIND_CAMERA) + UP * around.robot_camera.z
    lands = mast - to_his_left * BESIDE_MAST + DOWN * BLOW_LANDS_BELOW_CAMERA
    bat_points = (to_camera + to_his_left * BAT_COMES_ACROSS + DOWN * BAT_DIPS).normalized()
    bring_fist(pose, "R", lands - bat_points * BAT_MEETS_MAST, bat_points, bend_towards=DOWN + RIGHT * 0.6)
    both_hands_on_bat(pose)
    look_at(pose, around.robot_camera, head_share=0.9)


def both_hands_on_bat(pose: Pose) -> None:
    """The left fist on the handle beside the right one, on the barrel's side of it: the bat is
    fastened in the right hand so near its knob that there is no room on the other side."""
    bat_points = grip_points(pose, "R")
    beside = fist_middle(pose, "R") + bat_points * FISTS_APART
    bring_fist(pose, "L", beside, bat_points, bend_towards=DOWN + LEFT * 0.6)
    curl_fingers(pose, "L", 62, thumb_degrees=30)


def held(pose: Pose, around: Around = FACING_THE_ROBOT) -> None:
    """His right forearm is in the robot's jaws and he is tearing at it: low on feet braced wide
    apart, the right one towards the robot, the body turned side on and pulled back from the
    gripper, the right elbow hanging below the jaws with the bat upright in the fist, the left hand
    going for the jaws, eyes on the robot."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", BACK * 0.10 + DOWN * 0.15 + LEFT * 0.03)
    turn(pose, "pelvis", UP, 18)
    for part, to_the_left, backwards in (("spine", 7, 2), ("chest", 6, 2), ("upper_chest", 5, 1)):
        turn(pose, part, UP, to_the_left)
        turn(pose, part, LEFT, -backwards)
    come_within_reach(pose, around.gripper, SHOULDER_FROM_JAWS["held"])
    reach(pose, LEG, "R", ankles["R"] + FORWARD * 0.32 + RIGHT * 0.04, bend_towards=FORWARD + RIGHT * 0.2)
    reach(pose, LEG, "L", ankles["L"] + BACK * 0.24 + LEFT * 0.12, bend_towards=FORWARD + LEFT * 0.7)
    level_foot(pose, "R", toes_out_degrees=0)
    level_foot(pose, "L", toes_out_degrees=50)
    reach_with_forearm(pose, "R", around.gripper, DOWN + RIGHT * 0.3, GRIPPED_ALONG_FOREARM)
    aim_grip(pose, "R", UP + BACK * 0.25 + LEFT * 0.15)
    go_for(pose, "L", around.gripper + LEFT * NEAR_JAW_BESIDE_HOLD, wrist_from_thing=LEFT * 0.08 + BACK * 0.05 + UP * 0.10)
    look_at(pose, around.robot_camera, head_share=0.8)


def subdued(pose: Pose, around: Around = FACING_THE_ROBOT) -> None:
    """Still gripped by the right forearm, and done: out of breath, the back rounded and the
    shoulders dropped, the head hanging, the gripped hand limp, the left hand open and half raised
    towards the robot."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", BACK * 0.04 + DOWN * 0.06)
    turn(pose, "pelvis", UP, 10)
    for part, forward, to_the_left in (("spine", 7, 5), ("chest", 9, 5), ("upper_chest", 8, 4)):
        turn(pose, part, LEFT, forward)
        turn(pose, part, UP, to_the_left)
    chest_ahead = pose.turned("upper_chest") @ FORWARD
    turn(pose, "clavicle.L", chest_ahead, -9)
    turn(pose, "clavicle.R", chest_ahead, 9)
    turn(pose, "head", pose.turned("upper_chest") @ LEFT, 30)
    come_within_reach(pose, around.gripper, SHOULDER_FROM_JAWS["subdued"])
    reach(pose, LEG, "R", ankles["R"] + FORWARD * 0.10 + RIGHT * 0.05, bend_towards=FORWARD)
    reach(pose, LEG, "L", ankles["L"] + BACK * 0.12 + LEFT * 0.06, bend_towards=FORWARD + LEFT * 0.3)
    level_foot(pose, "R", toes_out_degrees=6)
    level_foot(pose, "L", toes_out_degrees=20)
    reach_with_forearm(pose, "R", around.gripper, DOWN + RIGHT * 0.5, GRIPPED_ALONG_FOREARM)
    swing(pose, "hand.R", forearm_axis(pose, "R"), forearm_axis(pose, "R") + DOWN * 0.7)
    curl_fingers(pose, "R", 22, thumb_degrees=8)
    half_raised = pose.joint("upper_arm.L") + FORWARD * 0.24 + DOWN * 0.16 + LEFT * 0.14
    reach(pose, ARM, "L", half_raised, bend_towards=DOWN + LEFT * 0.5 + BACK * 0.3)
    point_hand(pose, "L", fingers=UP + FORWARD * 0.35, palm=FORWARD + DOWN * 0.2)
    curl_fingers(pose, "L", 10, thumb_degrees=4)


def come_within_reach(pose: Pose, jaws: Vector, reach_of_arm: float) -> None:
    """Shifts the whole body over the floor, towards the jaws, by as much as its right shoulder is
    too far from them for the gripped arm. Where the arm holds the jaws as usual, that is nothing."""
    apart = jaws - pose.joint("upper_arm.R")
    level = Vector((apart.x, apart.y, 0.0))
    level_reach = max(reach_of_arm ** 2 - apart.z ** 2, 0.0) ** 0.5
    if level.length > level_reach:
        shift(pose, "pelvis", level.normalized() * (level.length - level_reach))


def go_for(pose: Pose, side: str, thing: Vector, wrist_from_thing: Vector) -> None:
    """An arm stretched out for a thing, the open hand over it like a claw about to close: the
    wrist is where the offset says, as seen from the thing, and the fingers point at it."""
    reach(pose, ARM, side, thing + wrist_from_thing, bend_towards=DOWN + OUTWARDS[side] * 0.5)
    point_hand(pose, side, fingers=thing - pose.joint(f"hand.{side}"), palm=DOWN)
    curl_fingers(pose, side, 42, thumb_degrees=18)
