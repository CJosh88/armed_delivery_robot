"""
The poses of someone lying on the floor: "knocked_down", an attacker thrown
onto his back, and "slumped", the person on the floor passed out and fallen over
sideways from sitting.

A lying pose starts like every other from the rest pose, standing at the
character's own point: the whole body is tipped over and let down first, and
the limbs are then laid out on the floor one by one. The heights are those at
which the two adults of the cast touch the floor without sinking into it.
"""

from mathutils import Vector

from in_blender.people.around import ALONE, Around
from in_blender.people.posing import (ARM, BACK, DOWN, FORWARD, LEFT, LEG, RIGHT, UP, Pose, curl_fingers, level_foot,
                                      point_hand, reach, shift, turn, turn_palm)

# How high the middle of the pelvis is when someone lies on their back, and on their side.
HIPS_ON_BACK, HIPS_ON_SIDE = 0.14, 0.20
THROWN_BACK = 0.42              # metres from where he stood to where his hips have landed
# How high these joints are when the part lies on the floor: what there is of it below the joint.
ANKLE_OF_LYING_FOOT, WRIST_OF_HAND_ON_ITS_BACK, WRIST_OF_HAND_ON_ITS_PALM = 0.08, 0.052, 0.06


def knocked_down(pose: Pose, around: Around = ALONE) -> None:
    """Thrown onto his back and winded, the feet about where he stood and the head away from
    whoever he was facing: the left knee up, the right leg fallen outwards, the right arm flung out
    beside his head with the palm up, the left hand on his stomach, the face turned to his right."""
    turn(pose, "pelvis", LEFT, -90)
    shift(pose, "pelvis", DOWN * (pose.joint("pelvis").z - HIPS_ON_BACK) + BACK * THROWN_BACK)
    turn(pose, "head", FORWARD, 32)
    turn(pose, "head", LEFT, -6)
    left_hip, right_hip = pose.joint("thigh.L"), pose.joint("thigh.R")
    sole_on_floor = pose.skeleton.rest_joint("foot.L").z
    reach(pose, LEG, "L", Vector((left_hip.x + 0.40, left_hip.y + 0.05, sole_on_floor)), bend_towards=UP + LEFT * 0.1)
    level_foot(pose, "L", toes_out_degrees=10)
    reach(pose, LEG, "R", Vector((right_hip.x + 0.66, right_hip.y - 0.20, ANKLE_OF_LYING_FOOT)),
          bend_towards=RIGHT + UP * 0.35)
    right_shoulder = pose.joint("upper_arm.R")
    beside_head = Vector((right_shoulder.x - 0.26, right_shoulder.y - 0.30, WRIST_OF_HAND_ON_ITS_BACK))
    reach(pose, ARM, "R", beside_head, bend_towards=RIGHT + FORWARD * 0.4 + DOWN * 0.3)
    turn_palm(pose, "R", UP)
    curl_fingers(pose, "R", 32, thumb_degrees=10)
    on_stomach = pose.joint("pelvis") + BACK * 0.17 + UP * 0.15 + LEFT * 0.03
    reach(pose, ARM, "L", on_stomach, bend_towards=LEFT + DOWN * 0.5)
    point_hand(pose, "L", fingers=RIGHT + FORWARD * 0.5, palm=DOWN)
    curl_fingers(pose, "L", 18, thumb_degrees=6)


def slumped(pose: Pose, around: Around = ALONE) -> None:
    """Passed out: fallen over to his right from sitting, onto the right hip and shoulder, the
    side of the helmet on the floor, the knees still drawn up in front of him, the right arm
    out along the floor and the left one hanging across his chest with its hand on the floor."""
    shift(pose, "pelvis", DOWN * (pose.joint("pelvis").z - HIPS_ON_SIDE) + BACK * 0.12)
    turn(pose, "pelvis", FORWARD, 75)
    own = pose.turned("pelvis")             # his own left and up, as he lies
    for part, further_over, curled, to_the_floor in (("spine", 7, 8, 5), ("chest", 7, 8, 6), ("upper_chest", 6, 6, 5)):
        turn(pose, part, FORWARD, further_over)
        turn(pose, part, own @ LEFT, curled)
        turn(pose, part, own @ UP, -to_the_floor)
    turn(pose, "clavicle.R", FORWARD, -14)  # the shoulder he lies on is pushed up towards the ear
    turn(pose, "head", FORWARD, 16)
    right_hip, left_hip = pose.joint("thigh.R"), pose.joint("thigh.L")
    reach(pose, LEG, "R", Vector((right_hip.x + 0.22, right_hip.y + 0.40, ANKLE_OF_LYING_FOOT)), bend_towards=FORWARD)
    reach(pose, LEG, "L", Vector((left_hip.x + 0.44, left_hip.y + 0.22, ANKLE_OF_LYING_FOOT + 0.03)),
          bend_towards=FORWARD + DOWN * 0.3)
    right_shoulder, left_shoulder = pose.joint("upper_arm.R"), pose.joint("upper_arm.L")
    along_floor = Vector((right_shoulder.x + 0.34, right_shoulder.y - 0.22, WRIST_OF_HAND_ON_ITS_BACK))
    reach(pose, ARM, "R", along_floor, bend_towards=FORWARD + LEFT * 0.4)
    turn_palm(pose, "R", UP)
    curl_fingers(pose, "R", 30, thumb_degrees=10)
    before_chest = Vector((left_shoulder.x + 0.30, left_shoulder.y - 0.04, WRIST_OF_HAND_ON_ITS_PALM))
    reach(pose, ARM, "L", before_chest, bend_towards=FORWARD + UP * 0.5)
    point_hand(pose, "L", fingers=FORWARD + RIGHT * 0.4, palm=DOWN)
    curl_fingers(pose, "L", 8, thumb_degrees=4)
