"""
Bending an arm or a leg so that its far end is at a given point: the triangle
hip, knee, ankle (or shoulder, elbow, wrist) solved by plain trigonometry, on
the orientations and positions that skeleton.py works with.

This is what keeps a foot where it stands: the body is placed first, then each
leg is bent to bring its ankle back to the spot.
"""

from math import atan2, sqrt

from mathutils import Matrix, Vector

from in_blender.motion.biped import Arm, Leg
from in_blender.motion.skeleton import Skeleton

NOT_QUITE = 1e-4                # metres short of fully straight or fully folded, where the triangle is still a triangle
# A straight leg has no side to bend to; its knee is taken to lean this far (metres) the way its hinge bends.
KNEE_LEANS_AHEAD = 0.02
HINGE_UNCLEAR_BELOW, HINGE_CLEAR_FROM = 0.1, 0.4    # sines of the bend between which a limb comes to show which way it bends


def reach(orientation: dict[str, Matrix], position: dict[str, Vector], limb: tuple[str, str, str],
          target: Vector, bend_towards: Vector) -> None:
    """Bends a limb (its upper bone, its lower bone, the bone at its end) so that the end is at
    target, or as near as the limb reaches. The middle joint goes to the side bend_towards
    points to. Both bones are turned the shortest way, so neither is twisted about its own
    length, and the end bone keeps the orientation it has."""
    upper, lower, end = limb
    root, middle, tip = position[upper], position[lower], position[end]
    upper_length, lower_length = (middle - root).length, (tip - middle).length
    to_target = target - root
    distance = min(max(to_target.length, abs(upper_length - lower_length) + NOT_QUITE),
                   upper_length + lower_length - NOT_QUITE)
    along = to_target.normalized()
    sideways = (bend_towards - bend_towards.dot(along) * along).normalized()
    middle_along = (upper_length ** 2 - lower_length ** 2 + distance ** 2) / (2 * distance)
    middle_out = sqrt(max(upper_length ** 2 - middle_along ** 2, 0.0))
    new_middle = root + middle_along * along + middle_out * sideways
    new_tip = root + distance * along
    upper_turn = (middle - root).rotation_difference(new_middle - root).to_matrix()
    lower_turn = (upper_turn @ (tip - middle)).rotation_difference(new_tip - new_middle).to_matrix() @ upper_turn
    orientation[upper] = upper_turn @ orientation[upper]
    orientation[lower] = lower_turn @ orientation[lower]
    position[lower], position[end] = new_middle, new_tip


def own_hinge(skeleton: Skeleton, orientation: dict[str, Matrix], limb: tuple[str, str, str]) -> Vector:
    """The axis a limb's elbow or knee is built to bend about, as the upper bone is turned now.
    It is read off the rest pose, in which arms and legs are a little bent."""
    upper, lower, end = limb
    return skeleton.turn_of(upper, orientation) @ skeleton.segment(upper, lower).cross(skeleton.segment(lower, end))


def side_of_own_hinge(skeleton: Skeleton, orientation: dict[str, Matrix], position: dict[str, Vector],
                      limb: tuple[str, str, str], target: Vector) -> Vector:
    """The side the middle joint has to be on, reaching for target, for the limb to bend about its
    own hinge: what to give reach() as bend_towards when the limb is too straight to show a side."""
    return (target - position[limb[0]]).cross(own_hinge(skeleton, orientation, limb))


def bend_about_own_hinge(skeleton: Skeleton, orientation: dict[str, Matrix], position: dict[str, Vector],
                         limb: tuple[str, str, str]) -> None:
    """Rolls the upper bone of a bent limb about its own length until its own hinge is the axis the
    limb is bent about now. A nearly straight limb has no such axis and is left as it is."""
    upper, lower, end = limb
    first, second = position[lower] - position[upper], position[end] - position[lower]
    bent_about = first.cross(second)
    bend = bent_about.length / (first.length * second.length)           # its sine
    sureness = min(1.0, max(0.0, (bend - HINGE_UNCLEAR_BELOW) / (HINGE_CLEAR_FROM - HINGE_UNCLEAR_BELOW)))
    if sureness > 0.0:
        roll = angle_about(first, own_hinge(skeleton, orientation, limb), bent_about) * sureness
        orientation[upper] = Matrix.Rotation(roll, 3, first) @ orientation[upper]


def roll_forearm_with_hand(skeleton: Skeleton, orientation: dict[str, Matrix], position: dict[str, Vector], arm: Arm) -> None:
    """Rolls the forearm's twist bone about the forearm's length as far as the hand is rolled over
    against the forearm, judged by the line of the knuckles. To be done whenever a hand or forearm
    has been turned; people/posing.py does the same for the poses made by hand."""
    along = position[arm.hand] - position[arm.forearm]
    knuckle_line = skeleton.segment(arm.little_knuckle, arm.index_knuckle)
    roll = angle_about(along, skeleton.turn_of(arm.forearm, orientation) @ knuckle_line,
                       skeleton.turn_of(arm.hand, orientation) @ knuckle_line)
    orientation[arm.twist] = Matrix.Rotation(roll, 3, along) @ orientation[arm.forearm]


def angle_about(axis: Vector, start: Vector, end: Vector) -> float:
    """The angle, in radians, by which turning about axis brings start as near to end as it can."""
    axis = axis.normalized()
    flat_start, flat_end = start - start.dot(axis) * axis, end - end.dot(axis) * axis
    return atan2(flat_start.cross(flat_end).dot(axis), flat_start.dot(flat_end))


def plant(skeleton: Skeleton, orientation: dict[str, Matrix], position: dict[str, Vector],
          leg: Leg, ankle_target: Vector) -> None:
    """Bends a leg so that its ankle is at ankle_target; the foot keeps the orientation it has.
    The knee stays on the side it is on, except that a knee never bends backwards: some recorded
    skeletons do (CMU subject 79 by up to 24 degrees). Such a knee is brought round to the front,
    the way its own hinge bends, and the further back it was, the less of its sideways lean is kept."""
    limb = (leg.thigh, leg.calf, leg.foot)
    hip, knee = position[leg.thigh], position[leg.calf]
    along = (ankle_target - hip).normalized()
    ahead = side_of_own_hinge(skeleton, orientation, position, limb, ankle_target).normalized()
    to_knee = knee - hip
    side = to_knee - to_knee.dot(along) * along
    backwards = min(side.dot(ahead), 0.0)
    sideways_kept = KNEE_LEANS_AHEAD / (KNEE_LEANS_AHEAD - backwards)
    reach(orientation, position, limb, ankle_target, (side - backwards * ahead) * sideways_kept + KNEE_LEANS_AHEAD * ahead)
    position[leg.toes] = position[leg.foot] + skeleton.turn_of(leg.foot, orientation) @ skeleton.segment(leg.foot, leg.toes)
