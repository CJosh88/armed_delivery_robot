"""
The skeleton of the Rocketbox avatars (3ds Max "Biped", every bone named
"Bip01 ...") and how it takes motion from the CMU motion-capture files: which
bone turns the way which recorded joint turns.

The two skeletons never rest in the same pose, so each row also says what the
bone's orientation is when the recorded joint is in the file's zero pose (a T):

    UPRIGHT  standing straight is the same in both: the bone's own rest
             orientation (trunk, head, shoulders, feet flat on the floor)
    LIMB     an arm or leg segment: the bone is swung, the shortest way, until
             it points the way the joint's segment points in the zero pose.
             `bone_end` and `joint_end` name the far end of the segment in each.
    CARRIED  as it rests on its parent (hands)

Bones without a row keep their rest pose on their parent: fingers and face.

Biped has a peculiarity. Its thighs are children of the lowest spine bone and
its collar bones children of the neck, yet a Biped keeps the thighs fixed to
the pelvis and the collar bones to the chest whatever spine and neck do (the
library's own animations move them back, frame by frame). HELD_BY names those
bones; skeleton.py keeps them in place.

Each forearm has a second bone, "ForeTwist", which is not Biped's own:
people/build/twist.py adds it, lying along the forearm, and hangs the skin near
the wrist on it. It is rolled about the forearm's length as far as the hand is
rolled over (limb_fit.roll_forearm_with_hand), so that the turn of a wrist is
spread along the forearm instead of wringing it at one end.
"""

from typing import NamedTuple

UPRIGHT, LIMB, CARRIED = "upright", "limb", "carried"


class Follow(NamedTuple):
    bone: str
    joint: str
    zero_pose: str
    bone_end: str = ""
    joint_end: str = ""


class Leg(NamedTuple):
    thigh: str
    calf: str
    foot: str
    toes: str
    hip_joint: str              # the recorded joints the leg is placed by
    ankle_joint: str


class Arm(NamedTuple):
    upper: str
    forearm: str
    hand: str
    twist: str                  # the forearm's second bone
    index_knuckle: str          # the first bones of the index and the little finger:
    little_knuckle: str         # the line between them shows how the hand is rolled


HIPS = "Bip01 Pelvis"
# A recorded elbow is a hinge. In the zero pose of every CMU file its axis leans this many degrees
# ahead of straight down, so that bending it brings the hand forward and a little up.
RECORDED_ELBOW_LEANS_AHEAD = 30.0

# In the CMU files LeftHand carries only the forearm's twist and LeftFingerBase the rest of the wrist,
# so the second one has the hand's whole turn. LeftShoulder never moves: it is the chest.
LEFT_SIDE = [
    Follow("Bip01 L Thigh", "LeftUpLeg", LIMB, "Bip01 L Calf", "LeftLeg"),
    Follow("Bip01 L Calf", "LeftLeg", LIMB, "Bip01 L Foot", "LeftFoot"),
    Follow("Bip01 L Foot", "LeftFoot", UPRIGHT),
    Follow("Bip01 L Toe0", "LeftToeBase", UPRIGHT),
    Follow("Bip01 L Clavicle", "LeftShoulder", UPRIGHT),
    Follow("Bip01 L UpperArm", "LeftArm", LIMB, "Bip01 L Forearm", "LeftForeArm"),
    Follow("Bip01 L Forearm", "LeftForeArm", LIMB, "Bip01 L Hand", "LeftHand"),
    Follow("Bip01 L Hand", "LeftFingerBase", CARRIED),
]


def on_the_right(name: str) -> str:
    return name.replace(" L ", " R ").replace("Left", "Right")


FOLLOWS = [
    Follow(HIPS, "Hips", UPRIGHT),
    Follow("Bip01 Spine", "LowerBack", UPRIGHT),
    Follow("Bip01 Spine1", "Spine", UPRIGHT),
    Follow("Bip01 Spine2", "Spine1", UPRIGHT),
    Follow("Bip01 Neck", "Neck1", UPRIGHT),
    Follow("Bip01 Head", "Head", UPRIGHT),
    *LEFT_SIDE,
    *(Follow(*(on_the_right(value) for value in row)) for row in LEFT_SIDE),
]

LEFT_LEG = Leg("Bip01 L Thigh", "Bip01 L Calf", "Bip01 L Foot", "Bip01 L Toe0", "LeftUpLeg", "LeftFoot")
LEGS = [LEFT_LEG, Leg(*(on_the_right(name) for name in LEFT_LEG))]

LEFT_ARM = Arm("Bip01 L UpperArm", "Bip01 L Forearm", "Bip01 L Hand", "Bip01 L ForeTwist",
               "Bip01 L Finger1", "Bip01 L Finger4")
ARMS = [LEFT_ARM, Arm(*(on_the_right(name) for name in LEFT_ARM))]

HELD_BY = {"Bip01 L Thigh": HIPS, "Bip01 R Thigh": HIPS,
           "Bip01 L Clavicle": "Bip01 Spine2", "Bip01 R Clavicle": "Bip01 Spine2"}
