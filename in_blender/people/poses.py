"""
How each pose looks that a session's state can name (src/scene_state.py). Every
pose is a function of its own that works the rest pose into shape with the
posing toolkit. Distances are metres and suit the two adults of the cast, who
have the same skeleton.

Every pose is given what the person has around them (around.py): the robot's
camera and its gripper. Those that are gripped by the robot, hit it or look at
it are made to fit; the others have no use for it.

A pose name that has no function yet is shown as the role's usual one: an
attacker stands, the person attacked cowers.
"""

from mathutils import Vector

from in_blender.people.around import ALONE, Around
from in_blender.people.poses_against_robot import bat_at_robot, held, subdued
from in_blender.people.poses_at_wall import fallen_onto_wall, slumped_against_wall
from in_blender.people.poses_fist_fight import fists_up, punches_robot
from in_blender.people.poses_on_floor import knocked_down, slumped
from in_blender.people.poses_protesting import protesting
from in_blender.people.poses_spraying import looking_round, spraying
from in_blender.people.posing import (ARM, BACK, DOWN, FORWARD, LEFT, LEG, OUTWARDS, RIGHT, UP, Pose, Skeleton, aim_grip,
                                      curl_fingers, level_foot, look_at, point_hand, reach, shift, turn, turn_palm)

# Where the forearms are that the person on the floor holds over their head, one metre in front
# of the attacker and facing them: the place the bat is raised over and comes down on.
GUARD_OF_PERSON_ON_FLOOR = Vector((0.86, 0.0, 0.96))
BAT_MEETS_GUARD = 0.56          # metres from the fist to where the barrel of the bat lands
# How high the hip joints of someone sitting on the floor are: what there is of them below the joints.
SEATED_HIP_HEIGHT = 0.115
WRIST_OVER_FLAT_HAND = 0.045    # how high a wrist is when its hand lies flat on the floor
# A foot that pushes off: its heel lifted by so many degrees about the ball of the foot, which
# stays on the floor, and how much higher that carries the ankle.
HEEL_LIFTED_DEGREES, ANKLE_RISES_ON_TOES = 35.0, 0.058
# An attacker has turned on the robot if it is this near, and no more than so many degrees off straight ahead.
TURNED_ON_WITHIN, FIGHTS_NO_FURTHER = 35.0, 1.6
# Someone sitting on the floor looks up at a robot that is in front of them and no further than this.
LOOKS_UP_WITHIN, LOOKS_UP_NO_FURTHER = 65.0, 3.5


def standing(pose: Pose, around: Around = ALONE) -> None:
    """On both feet with the weight a little on the right one, arms hanging."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", RIGHT * 0.025 + DOWN * 0.01)
    turn(pose, "pelvis", FORWARD, -2.5)
    turn(pose, "chest", FORWARD, 3)
    turn(pose, "chest", LEFT, 4)
    for side, outwards in OUTWARDS.items():
        reach(pose, LEG, side, ankles[side] + outwards * 0.03, bend_towards=FORWARD)
        level_foot(pose, side, toes_out_degrees=8)
        shoulder = pose.joint(f"upper_arm.{side}")
        reach(pose, ARM, side, shoulder + DOWN * 0.53 + outwards * 0.06 + FORWARD * 0.05, bend_towards=BACK + outwards * 0.4)
        turn_palm(pose, side, BACK * 0.5 - outwards)
        curl_fingers(pose, side, 24, thumb_degrees=8)
    turn(pose, "head", LEFT, 5)


def let_bat_hang(pose: Pose) -> None:
    """Bends the right wrist of a hanging arm so that a bat in its fist points at the floor ahead."""
    aim_grip(pose, "R", FORWARD + DOWN * 0.8)


def walking(pose: Pose, around: Around = ALONE) -> None:
    """In the middle of a stride: the left foot just down in front, the right leg trailing with
    its heel off the floor, the shoulders turned against the hips, the left arm swung back and
    the right one a little forward, the bat low at his side."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", DOWN * 0.035)
    turn(pose, "pelvis", UP, -6)
    turn(pose, "spine", LEFT, 3)
    turn(pose, "chest", UP, 10)
    turn(pose, "head", UP, -4)
    reach(pose, LEG, "L", ankles["L"] + FORWARD * 0.30, bend_towards=FORWARD)
    level_foot(pose, "L", toes_out_degrees=4)
    reach(pose, LEG, "R", ankles["R"] + BACK * 0.30 + UP * ANKLE_RISES_ON_TOES, bend_towards=FORWARD)
    level_foot(pose, "R", toes_out_degrees=6)
    turn(pose, "foot.R", LEFT, HEEL_LIFTED_DEGREES)
    turn(pose, "toe.R", LEFT, -HEEL_LIFTED_DEGREES)
    for side, outwards, ahead in (("L", LEFT, -0.12), ("R", RIGHT, 0.07)):
        shoulder = pose.joint(f"upper_arm.{side}")
        hanging = shoulder + DOWN * 0.52 + outwards * 0.07 + FORWARD * ahead
        reach(pose, ARM, side, hanging, bend_towards=BACK + outwards * 0.4)
        turn_palm(pose, side, BACK * 0.5 - outwards)
        curl_fingers(pose, side, 28, thumb_degrees=10)
    let_bat_hang(pose)


def bat_raised(pose: Pose, around: Around = ALONE) -> None:
    """Right-handed, wound up to strike: left foot forward, weight back on the bent right leg, the
    trunk turned to the right, the fist above the right ear with the bat going up and back over
    the shoulder, the left arm in front, eyes on whoever the blow is for: the robot if he has
    turned on it, or else the person on the floor."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", DOWN * 0.07 + BACK * 0.05)
    turn(pose, "pelvis", UP, -18)
    for part, to_the_right in (("spine", 8), ("chest", 8), ("upper_chest", 6)):
        turn(pose, part, UP, -to_the_right)
    turn(pose, "spine", LEFT, -4)
    reach(pose, LEG, "L", ankles["L"] + FORWARD * 0.22 + LEFT * 0.03, bend_towards=FORWARD)
    reach(pose, LEG, "R", ankles["R"] + BACK * 0.22 + RIGHT * 0.08, bend_towards=FORWARD + RIGHT * 0.6)
    level_foot(pose, "L", toes_out_degrees=5)
    level_foot(pose, "R", toes_out_degrees=40)
    shoulders = pose.turned("upper_chest")          # sideways and back as the turned shoulders have them
    turn(pose, "clavicle.R", shoulders @ FORWARD, -16)
    above_ear = pose.joint("head") + UP * 0.15 + shoulders @ (RIGHT * 0.21 + BACK * 0.08)
    reach(pose, ARM, "R", above_ear, bend_towards=shoulders @ (RIGHT + BACK * 0.5) + UP * 0.25)
    aim_grip(pose, "R", shoulders @ (BACK * 0.75 + RIGHT * 0.2) + UP * 0.7)
    reach(pose, ARM, "L", pose.joint("upper_arm.L") + FORWARD * 0.28 + DOWN * 0.22 + RIGHT * 0.10,
          bend_towards=DOWN + LEFT * 0.6 + BACK * 0.3)
    curl_fingers(pose, "L", 40, thumb_degrees=15)
    look_at(pose, robot_if_turned_on_it(around) or GUARD_OF_PERSON_ON_FLOOR, head_share=0.85)


def bat_on_person(pose: Pose, around: Around = ALONE) -> None:
    """The blow has landed, a short chop like a hammer's: knees bent, the trunk bent and turned
    into it, the right elbow low by the ribs and the fist in front of the chest, the barrel of
    the bat on the person on the floor."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    shift(pose, "pelvis", DOWN * 0.11 + BACK * 0.06)
    turn(pose, "pelvis", UP, 10)
    for part, forward, to_the_left in (("spine", 9, 5), ("chest", 8, 6), ("upper_chest", 6, 5)):
        turn(pose, part, LEFT, forward)
        turn(pose, part, UP, to_the_left)
    reach(pose, LEG, "L", ankles["L"] + FORWARD * 0.24 + LEFT * 0.04, bend_towards=FORWARD)
    reach(pose, LEG, "R", ankles["R"] + BACK * 0.24 + RIGHT * 0.06, bend_towards=FORWARD + RIGHT * 0.3)
    level_foot(pose, "L", toes_out_degrees=5)
    level_foot(pose, "R", toes_out_degrees=30)
    bat_points = (FORWARD * 0.9 + DOWN * 0.42 + LEFT * 0.06).normalized()
    fist = GUARD_OF_PERSON_ON_FLOOR - bat_points * BAT_MEETS_GUARD
    reach(pose, ARM, "R", fist, bend_towards=DOWN + RIGHT * 0.35 + BACK * 0.3)
    aim_grip(pose, "R", bat_points)
    behind_hip = pose.joint("upper_arm.L") + DOWN * 0.30 + LEFT * 0.20 + BACK * 0.18
    reach(pose, ARM, "L", behind_hip, bend_towards=BACK + LEFT * 0.5)
    curl_fingers(pose, "L", 45, thumb_degrees=20)
    look_at(pose, GUARD_OF_PERSON_ON_FLOOR, head_share=0.9)


def cowering(pose: Pose, around: Around = ALONE) -> None:
    """Sitting on the floor with the knees drawn up, back hunched and turned to the left, away from
    whoever stands in front, chin on the chest, both forearms crossed over the head."""
    sit(pose, lean_degrees=42, turned_degrees=28)
    turn(pose, "head", LEFT, 20)
    for side, outwards, ahead in (("L", LEFT, 0.46), ("R", RIGHT, 0.40)):
        hip = pose.joint(f"thigh.{side}")
        reach(pose, LEG, side, Vector((hip.x + ahead, hip.y, ankle_height(pose))) + outwards * 0.05,
              bend_towards=UP + outwards * 0.15)
        level_foot(pose, side)
    crown = pose.joint("head") + pose.turned("head") @ UP * 0.10
    for side, outwards in OUTWARDS.items():
        above = 0.115 if side == "L" else 0.155           # one forearm lies on top of the other
        wrist = crown + UP * above - outwards * 0.06 + FORWARD * (0.07 if side == "L" else 0.01)
        reach(pose, ARM, side, wrist, bend_towards=FORWARD + outwards * 1.2 + UP * 0.2)
        # Each hand lies on the far side of the helmet, fingers down over it.
        point_hand(pose, side, fingers=BACK * 0.6 + DOWN * 0.7 - outwards, palm=crown - wrist)
        curl_fingers(pose, side, 28, thumb_degrees=12)


def sitting_hurt(pose: Pose, around: Around = ALONE) -> None:
    """Sitting slumped, one knee up and the other leg fallen outwards, the left hand flat on the
    floor to hold himself up, the right hand holding the back of his head under the helmet."""
    sit(pose, lean_degrees=30, turned_degrees=-6)
    turn(pose, "head", LEFT, 4)
    turn(pose, "head", FORWARD, -8)
    if around.robot_in_front(LOOKS_UP_WITHIN, LOOKS_UP_NO_FURTHER):
        look_at(pose, around.robot_camera, head_share=0.75)
    left_hip, right_hip = pose.joint("thigh.L"), pose.joint("thigh.R")
    left_ankle = Vector((left_hip.x + 0.45, left_hip.y + 0.06, ankle_height(pose)))
    reach(pose, LEG, "L", left_ankle, bend_towards=UP + LEFT * 0.2)
    level_foot(pose, "L")
    right_ankle = Vector((right_hip.x + 0.60, right_hip.y - 0.16, ankle_height(pose)))
    reach(pose, LEG, "R", right_ankle, bend_towards=UP * 0.6 + RIGHT * 0.8)
    level_foot(pose, "R", toes_out_degrees=35)
    beside_hip = Vector((left_hip.x - 0.10, left_hip.y + 0.28, WRIST_OVER_FLAT_HAND))
    reach(pose, ARM, "L", beside_hip, bend_towards=BACK + LEFT * 0.4)
    point_hand(pose, "L", fingers=LEFT + BACK * 0.3, palm=DOWN)
    curl_fingers(pose, "L", 6)
    nape = pose.joint("head") + BACK * 0.105 + RIGHT * 0.075 + UP * 0.035
    reach(pose, ARM, "R", nape, bend_towards=RIGHT + UP * 0.5 + FORWARD * 0.2)
    point_hand(pose, "R", fingers=LEFT + UP * 0.25 + FORWARD * 0.1, palm=FORWARD + DOWN * 0.2)
    curl_fingers(pose, "R", 22, thumb_degrees=10)


def robot_if_turned_on_it(around: Around) -> Vector | None:
    """The robot's camera, if the robot is what the attacker has in front of him."""
    return around.robot_camera if around.robot_in_front(TURNED_ON_WITHIN, FIGHTS_NO_FURTHER) else None


def sit(pose: Pose, lean_degrees: float, turned_degrees: float) -> None:
    """Hips down to the floor and a little behind the character's own point, the back curved forward
    by lean_degrees in all and the upper body turned to the left by turned_degrees."""
    shift(pose, "pelvis", DOWN * (pose.joint("thigh.L").z - SEATED_HIP_HEIGHT) + BACK * 0.12)
    turn(pose, "pelvis", LEFT, -12)
    for part, share in (("spine", 0.36), ("chest", 0.36), ("upper_chest", 0.28)):
        turn(pose, part, LEFT, lean_degrees * share)
        turn(pose, part, UP, turned_degrees * share)


def ankle_height(pose: Pose) -> float:
    return pose.skeleton.rest_joint("foot.L").z


POSES = {
    "attacker": {"standing": standing, "bat_raised": bat_raised, "bat_on_person": bat_on_person,
                 "bat_at_robot": bat_at_robot, "held": held, "subdued": subdued, "walking": walking,
                 "knocked_down": knocked_down, "spraying": spraying, "looking_round": looking_round,
                 "fallen_onto_wall": fallen_onto_wall, "slumped_against_wall": slumped_against_wall,
                 "fists_up": fists_up, "punches_robot": punches_robot,
                 "protesting": protesting},
    "victim": {"cowering": cowering, "sitting_hurt": sitting_hurt, "slumped": slumped},
}
USUAL = {"attacker": "standing", "victim": "cowering"}
FACES = {"bat_raised": "angry", "bat_on_person": "shouting", "cowering": "afraid", "sitting_hurt": "in_pain",
         "bat_at_robot": "shouting", "held": "angry", "subdued": "winded", "walking": "angry",
         "knocked_down": "in_pain", "slumped": "passed_out", "fallen_onto_wall": "passed_out",
         "slumped_against_wall": "in_pain", "fists_up": "angry", "punches_robot": "shouting",
         "protesting": "shouting"}


def pose_for(role: str, name: str, skeleton: Skeleton, around: Around | None = None, holds: str | None = None) -> Pose:
    """The pose of that name, made for what the person has around them (around.py): without it,
    each pose is made for the surroundings it is usual in. Someone who stands with a bat lets it hang."""
    pose = Pose(skeleton)
    make = POSES[role].get(name, POSES[role][USUAL[role]])
    if around is None:
        make(pose)
    else:
        make(pose, around)
    if make is standing and holds == "bat":
        let_bat_hang(pose)
    return pose


def face_for(name: str) -> str:
    """The expression that goes with a pose."""
    return FACES.get(name, "neutral")
