"""
A pose of the arm as its joint angles, the angles that bring the gripper to a
point (inverse kinematics, solved by plain trigonometry), and the way back from
angles to points. Plain arithmetic, no Blender, so it can be tried out on its own.

The arm has four turning joints. The shoulder swings the whole arm about a
vertical axis; the shoulder, the elbow and the wrist then each bend it up or
down within one upright plane. So reaching a point is: swing the plane to the
point, then solve the two-bar triangle shoulder, elbow, wrist inside it.
"""

import math
from typing import NamedTuple

from in_blender.robot_body.measures import (FOREARM, HAND, JAWS_AT_REST, REACH, SHOULDER,
                                            STRAIGHTEST_ELBOW_DEGREES, UPPER_ARM)


class Pose(NamedTuple):
    yaw: float          # degrees the whole arm is swung to the left of straight ahead
    shoulder: float     # degrees the upper arm points above the horizontal
    elbow: float        # degrees the forearm is bent up from the line of the upper arm
    wrist: float        # degrees the hand is bent up from the line of the forearm
    jaws: float         # metres between the gripper's two pads


# Folded beside the mast: upper arm down, forearm back up along it, hand hanging in front.
REST = Pose(yaw=0.0, shoulder=-97.0, elbow=165.0, wrist=-140.0, jaws=JAWS_AT_REST)

FURTHEST_WRIST = math.sqrt(UPPER_ARM ** 2 + FOREARM ** 2
                           + 2 * UPPER_ARM * FOREARM * math.cos(math.radians(STRAIGHTEST_ELBOW_DEGREES)))
NEAREST_WRIST = 0.20


def reaching(point: tuple, hand_pitch: float, jaws: float) -> Pose:
    """The pose that puts the hold point at a point of the robot's frame, with the hand pointing
    hand_pitch degrees above the horizontal. A point out of reach is reached towards as far as the arm goes."""
    ahead, left, up = pulled_within_reach(point)
    yaw = math.atan2(left, ahead)
    out = math.hypot(ahead, left)                           # from here on, inside the arm's upright plane
    wrist_out = out - HAND * math.cos(math.radians(hand_pitch))
    wrist_up = up - HAND * math.sin(math.radians(hand_pitch))
    distance = min(max(math.hypot(wrist_out, wrist_up), NEAREST_WRIST), FURTHEST_WRIST)
    bend = math.acos((distance ** 2 - UPPER_ARM ** 2 - FOREARM ** 2) / (2 * UPPER_ARM * FOREARM))
    # The elbow hangs below the line from shoulder to wrist, as a person's does.
    below = math.atan2(FOREARM * math.sin(bend), UPPER_ARM + FOREARM * math.cos(bend))
    shoulder = math.degrees(math.atan2(wrist_up, wrist_out) - below)
    elbow = math.degrees(bend)
    return Pose(math.degrees(yaw), shoulder, elbow, hand_pitch - shoulder - elbow, jaws)


def pulled_within_reach(point: tuple) -> tuple[float, float, float]:
    """The point as seen from the shoulder, moved towards it if the arm is too short."""
    from_shoulder = [a - b for a, b in zip(point, SHOULDER)]
    distance = math.hypot(*from_shoulder)
    shorten = min(1.0, REACH / distance)
    return tuple(length * shorten for length in from_shoulder)


def joints_of(pose: Pose) -> dict[str, tuple[float, float, float]]:
    """Where the elbow, the wrist and the hold point are in the robot's frame."""
    yaw = math.radians(pose.yaw)
    places, out, up, pitch = {}, 0.0, 0.0, 0.0
    for name, turn, length in (("elbow", pose.shoulder, UPPER_ARM), ("wrist", pose.elbow, FOREARM),
                               ("hold", pose.wrist, HAND)):
        pitch += math.radians(turn)
        out += length * math.cos(pitch)
        up += length * math.sin(pitch)
        places[name] = (SHOULDER[0] + out * math.cos(yaw), SHOULDER[1] + out * math.sin(yaw), SHOULDER[2] + up)
    return places

