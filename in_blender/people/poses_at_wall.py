"""
The poses of someone who has gone down against a wall: "fallen_onto_wall", on
his knees at its foot with his chest and his cheek against it, and
"slumped_against_wall", sitting on the floor with his back to it.

Each is the end of a way down in two parts: he goes onto the wall, and then
down it. The way is made here too, as the pose so far gone through each part
(0 to 1): a replay asks for it frame by frame (acting/down_the_wall.py), and a
still is its end. The wall's face is half a metre from where he stood, ahead of
him in the one and behind him in the other.
"""

from mathutils import Vector

from in_blender.people.around import ALONE, Around
from in_blender.people.posing import (ARM, BACK, DOWN, FORWARD, LEFT, LEG, OUTWARDS, RIGHT, UP, Pose, curl_fingers,
                                      level_foot, point_hand, reach, shift, turn, turn_palm)

WALL = 0.5                      # metres from where he stood to the wall's face
# Onto the wall: his hips come this near to it, and on his knees his hip joints are this high.
HIPS_TOWARDS_WALL, KNEELS_AT = 0.13, 0.37
LEANS_ON_WALL, SLUMPS_ON_WALL = 24.0, 31.0      # degrees his trunk leans forward as it meets the wall, and at the end
HAND_ON_WALL_ENDS_AT = 0.42     # metres above the floor at which the hand that slid down the wall comes to rest
FEET_APART = 0.13               # each foot this far out from where it is at rest: as he stood spraying
# With his back to the wall: his hips go this far back to meet it, and sitting, his hip joints are this high.
HIPS_BACK_TO_WALL, SITS_AT = 0.31, 0.115


def fallen_onto_wall(pose: Pose, around: Around = ALONE) -> None:
    falling_onto_wall(pose, onto=1.0, down=1.0)


def slumped_against_wall(pose: Pose, around: Around = ALONE) -> None:
    sliding_down_wall(pose, onto=1.0, down=1.0)


def eased(share: float) -> float:
    share = min(1.0, max(0.0, share))
    return share * share * (3.0 - 2.0 * share)


def falling_onto_wall(pose: Pose, onto: float, down: float, hand_was_at: float = 1.45) -> None:
    """Shot from behind at a wall he faced: he pitches forward until his chest and the side of his
    face are on it (onto), his knees give, and he slides down it onto them (down), his left hand,
    which was up at the wall at the height hand_was_at, dragging down the bricks."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    stands_at = pose.joint("thigh.L").z
    shift(pose, "pelvis", FORWARD * HIPS_TOWARDS_WALL * onto + DOWN * ((stands_at - KNEELS_AT) * down + 0.03 * onto))
    lean = LEANS_ON_WALL * onto + (SLUMPS_ON_WALL - LEANS_ON_WALL) * down
    for part, share in (("spine", 0.3), ("chest", 0.35), ("upper_chest", 0.35)):
        turn(pose, part, LEFT, lean * share)
        turn(pose, part, FORWARD, 6.0 * down * share)           # sagging to his right as he goes down
    turn(pose, "head", UP, 55.0 * onto)                         # his right cheek comes to the wall
    turn(pose, "head", LEFT, 14.0 * down)
    for side, outwards in OUTWARDS.items():
        # The shins come down onto the floor behind the knees, the feet turned over onto their tops.
        ankle = ankles[side] + outwards * FEET_APART + BACK * 0.06 * down + DOWN * 0.012 * down
        reach(pose, LEG, side, ankle, bend_towards=FORWARD + outwards * 0.15)
        level_foot(pose, side, toes_out_degrees=6)
        turn(pose, f"foot.{side}", LEFT, 68.0 * eased((down - 0.55) / 0.45))
        hang_arm(pose, side, palm_up=down)
    shoulder = pose.joint("upper_arm.L")
    slid = eased(0.3 * onto + 0.7 * down)
    hand_height = min(hand_was_at + (HAND_ON_WALL_ENDS_AT - hand_was_at) * slid, shoulder.z + 0.30)
    on_wall = Vector((WALL - 0.06, shoulder.y + 0.10, hand_height))
    reach(pose, ARM, "L", on_wall, bend_towards=DOWN + LEFT * 0.6)
    point_hand(pose, "L", fingers=UP + LEFT * 0.3, palm=FORWARD)
    curl_fingers(pose, "L", 18, thumb_degrees=6)


def sliding_down_wall(pose: Pose, onto: float, down: float) -> None:
    """Sent backwards against a wall behind him: his back strikes it (onto), his legs give, and he
    slides down it until he sits (down), the left leg out in front of him, the right knee up and
    fallen outwards, his head on his chest."""
    ankles = {side: pose.joint(f"foot.{side}") for side in "LR"}
    stands_at = pose.joint("thigh.L").z
    shift(pose, "pelvis", BACK * HIPS_BACK_TO_WALL * onto + DOWN * ((stands_at - SITS_AT) * down + 0.02 * onto))
    lean = -7.0 * onto + 15.0 * down                            # thrown back onto the wall, then slumped forward off it
    for part, share in (("spine", 0.3), ("chest", 0.35), ("upper_chest", 0.35)):
        turn(pose, part, LEFT, lean * share)
        turn(pose, part, FORWARD, -5.0 * down * share)
    turn(pose, "head", LEFT, -10.0 * onto + 38.0 * down)        # back against the bricks, then down on his chest
    turn(pose, "head", FORWARD, -12.0 * down)
    hip = pose.joint("thigh.L")
    # His heels slide out as he goes down: the left leg all the way, the right foot stays nearer and its knee comes up.
    left = Vector((ankles["L"].x + 0.72 * down, ankles["L"].y + 0.05 * down, ankles["L"].z))
    right = Vector((ankles["R"].x + 0.30 * down, ankles["R"].y - 0.12 * down, ankles["R"].z))
    reach(pose, LEG, "L", left, bend_towards=UP + LEFT * 0.1)
    level_foot(pose, "L", toes_out_degrees=14)
    turn(pose, "foot.L", LEFT, -55.0 * eased((down - 0.5) / 0.5))       # onto its heel, the toes up
    reach(pose, LEG, "R", right, bend_towards=UP + RIGHT * (0.2 + 0.9 * down))
    level_foot(pose, "R", toes_out_degrees=10 + 30 * down)
    for side in "LR":
        hang_arm(pose, side, palm_up=down, beside=hip)


def hang_arm(pose: Pose, side: str, palm_up: float, beside: Vector | None = None) -> None:
    """An arm that hangs from its shoulder with nothing left in it, the hand coming to lie on the
    floor, on its back, as the shoulder comes down: beside the hips, if they are given."""
    outwards = OUTWARDS[side]
    shoulder = pose.joint(f"upper_arm.{side}")
    hangs = shoulder + DOWN * 0.56 + outwards * 0.07 + FORWARD * 0.03
    if beside is not None:
        hangs = Vector((beside.x + 0.12, hangs.y + outwards.y * 0.12 * palm_up, hangs.z))
    hangs.z = max(hangs.z, 0.05)
    reach(pose, ARM, side, hangs, bend_towards=BACK + outwards * 0.5)
    turn_palm(pose, side, (BACK * 0.5 - outwards) * (1.0 - palm_up) + UP * palm_up)
    curl_fingers(pose, side, 30, thumb_degrees=10)
