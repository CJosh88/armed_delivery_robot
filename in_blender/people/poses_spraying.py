"""
The poses of the man with the spray can: "spraying", with the can at the spot
of the wall he is painting, and "looking_round", the same with his head turned
over his shoulder to the robot.

He sprays with his left hand. He stands half a metre from the wall and moves
with the can: he leans and steps a little to the side it is on, and bends his
knees and back as it goes low. Where the can is comes from what is around him
(around.py); without that, it is in front of his left shoulder.
"""

from mathutils import Vector

from in_blender.people.around import ALONE, Around
from in_blender.people.posing import (ARM, BACK, DOWN, FORWARD, LEFT, LEG, OUTWARDS, UP, Pose, aim_grip,
                                      curl_fingers, level_foot, look_at, reach, shift, turn, turn_palm)

CAN_HAND, FREE_HAND = "L", "R"
USUAL_SPOT = Vector((0.5, 0.15, 1.45))      # in front of the left shoulder, on a wall half a metre ahead
SHOULDER_TO_THE_LEFT = 0.15     # metres from the middle of his body to the shoulder of the arm that sprays
CAN_FROM_WALL = 0.20            # metres from the wall to the middle of the fist that holds the can
# He moves his body this share of the way the can goes to either side of him, and no further than this.
FOLLOWS_SIDEWAYS, MOST_SIDEWAYS = 0.55, 0.22
# Below this height of the can he starts to go down with it: by this share of what it is lower, at most by this.
BENDS_BELOW, GOES_DOWN_BY, MOST_DOWN = 1.25, 0.6, 0.38
FEET_APART = 0.13               # each foot this far out from where it is at rest
# The head turns no further than this over a shoulder; the trunk and the eyes do the rest.
TRUNK_TURNS_TO_ROBOT = 38.0


def spraying(pose: Pose, around: Around = ALONE) -> None:
    """Feet apart and square to the wall, the left arm out with the can upright in its fist a
    hand's breadth off the wall, the right arm hanging, eyes on the paint."""
    spot = around.sprays_at or USUAL_SPOT
    stand_at_wall(pose, spot)
    hold_can_to(pose, spot)
    look_at(pose, spot, head_share=0.9)


def looking_round(pose: Pose, around: Around = ALONE) -> None:
    """Still spraying, but the shoulders and the head have come round to the robot behind him."""
    spot = around.sprays_at or USUAL_SPOT
    stand_at_wall(pose, spot)
    camera = around.robot_camera
    if camera is not None:
        to_the_left = 1.0 if camera.y >= 0.0 else -1.0
        for part, share in (("spine", 0.3), ("chest", 0.35), ("upper_chest", 0.35)):
            turn(pose, part, UP, to_the_left * TRUNK_TURNS_TO_ROBOT * share)
    hold_can_to(pose, spot)
    if camera is not None:
        look_at(pose, camera, head_share=0.8)


def stand_at_wall(pose: Pose, spot: Vector) -> None:
    """The body where the can's place puts it: over to the can's side, and down with a low can."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    sideways = max(-MOST_SIDEWAYS, min(MOST_SIDEWAYS, FOLLOWS_SIDEWAYS * (spot.y - SHOULDER_TO_THE_LEFT)))
    down = max(0.0, min(MOST_DOWN, GOES_DOWN_BY * (BENDS_BELOW - spot.z)))
    shift(pose, "pelvis", LEFT * sideways + DOWN * (0.02 + down) + BACK * (0.25 * down))
    lean = 55.0 * down
    for part, share in (("spine", 0.4), ("chest", 0.35), ("upper_chest", 0.25)):
        turn(pose, part, LEFT, lean * share)
        turn(pose, part, FORWARD, -40.0 * sideways * share)
    for side, outwards in OUTWARDS.items():
        foot = ankles[side] + outwards * FEET_APART + LEFT * 0.4 * sideways
        reach(pose, LEG, side, foot, bend_towards=FORWARD + outwards * 0.3)
        level_foot(pose, side, toes_out_degrees=12)
    shoulder, outwards = pose.joint(f"upper_arm.{FREE_HAND}"), OUTWARDS[FREE_HAND]
    hangs_at = shoulder + DOWN * 0.52 + outwards * 0.08 + FORWARD * 0.04
    reach(pose, ARM, FREE_HAND, hangs_at, bend_towards=BACK + outwards * 0.4)
    turn_palm(pose, FREE_HAND, BACK * 0.5 - outwards)
    curl_fingers(pose, FREE_HAND, 26, thumb_degrees=8)


def hold_can_to(pose: Pose, spot: Vector) -> None:
    """The fist in front of the spot, the can upright in it and pointing at the wall."""
    fist = Vector((spot.x - CAN_FROM_WALL, spot.y, spot.z))
    reach(pose, ARM, CAN_HAND, fist, bend_towards=DOWN + OUTWARDS[CAN_HAND] * 0.7)
    aim_grip(pose, CAN_HAND, UP)
