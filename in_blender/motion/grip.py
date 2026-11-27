"""
A hand closed round a handle about three centimetres thick, such as the bat's.

Motion capture has no fingers, so the fist is made here, as rotations of the
finger bones that are laid over any pose (Pose.with_rotations). The same
measurements say where the handle lies in a fist, which is where the other
hand of a two-handed grip has to be (two_hands.py).

A handle lies across the palm in front of the knuckles and comes out of the
fist on the thumb's side, as people/holding.py fastens a held thing.
"""

from math import radians

from mathutils import Matrix, Quaternion, Vector

from in_blender.motion import biped, limb_fit
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

SIDES = ("L", "R")
FINGERS = (1, 2, 3, 4)                      # Biped numbers them from the index finger; 0 is the thumb
JOINTS = ("", "1", "2")                     # and their joints from the knuckle outwards
# How far each joint of a finger closes round the handle, in degrees, knuckle first.
FINGER_CURL = (62.0, 78.0, 55.0)
# The thumb swings across the palm at its base and bends round the handle, over the fingers.
THUMB_ACROSS, THUMB_CURL = 38.0, (12.0, 30.0)
HANDLE_IN_FRONT_OF_KNUCKLES = 0.030         # metres from the middle knuckle's joint to the handle's axis
WRIST_TURNS_AT_MOST = radians(70.0)         # as far as pointing() turns a wrist


def bone(side: str, part: str) -> str:
    return f"Bip01 {side} {part}"


def hand_axes(skeleton: Skeleton, side: str) -> tuple[Vector, Vector, Vector]:
    """Three directions of a hand at rest, in the character's space: along the hand to the knuckles,
    across the knuckles from the little finger to the index finger, and the way the palm faces."""
    knuckle = lambda finger: skeleton.head[bone(side, f"Finger{finger}")]
    along = (knuckle(2) - skeleton.head[bone(side, "Hand")]).normalized()
    across = (knuckle(1) - knuckle(4)).normalized()
    palm_faces = along.cross(across) if side == "L" else across.cross(along)
    return along, across, palm_faces.normalized()


def handle_at_rest(skeleton: Skeleton, side: str) -> tuple[Vector, Vector]:
    """Where a handle lies in the fist of a hand at rest: the middle of the fist, and the way
    the handle points out of it on the thumb's side."""
    _, across, palm_faces = hand_axes(skeleton, side)
    return skeleton.head[bone(side, "Finger2")] + HANDLE_IN_FRONT_OF_KNUCKLES * palm_faces, across


def handle_in(skeleton: Skeleton, pose: Pose, side: str = "R") -> tuple[Vector, Vector]:
    """Where a handle held in a hand lies in a pose: the middle of the fist and the way the handle
    points out of it, in the space the pose is in. The far end of a bat is the middle plus the
    direction times its length beyond the fist."""
    orientation = skeleton.orientations(pose)
    hand = bone(side, "Hand")
    turn = skeleton.turn_of(hand, orientation)
    middle, points = handle_at_rest(skeleton, side)
    wrist = skeleton.positions(orientation, pose.hips_position)[hand]
    return wrist + turn @ (middle - skeleton.head[hand]), turn @ points


def pointing(skeleton: Skeleton, pose: Pose, direction: Vector, side: str = "R", weight: float = 1.0) -> Pose:
    """A pose with one wrist turned, the shortest way, towards having a handle held in that fist
    point along `direction` (in the space the pose is in); with a weight below 1 only part of the
    way. For a bat carried in one hand through a clip that was recorded empty-handed, where it
    would otherwise hang wherever the knuckles happen to point, which is often through the thigh.

    A wrist only turns so far. A handle that points more than that away from the direction is
    turned less, and one that points the opposite way is left alone, so that a bat coming down
    from over the head is taken hold of gradually and never flipped."""
    arm = biped.ARMS[SIDES.index(side)]
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    points_now = skeleton.turn_of(arm.hand, orientation) @ handle_at_rest(skeleton, side)[1]
    off_by = points_now.angle(direction)
    beyond = max(off_by - WRIST_TURNS_AT_MOST, 0.0)
    turned = min(off_by, WRIST_TURNS_AT_MOST) * max(0.0, 1.0 - beyond / WRIST_TURNS_AT_MOST) * weight
    orientation[arm.hand] = Matrix.Rotation(turned, 3, points_now.cross(direction)) @ orientation[arm.hand]
    limb_fit.roll_forearm_with_hand(skeleton, orientation, position, arm)
    return pose.with_rotations({bone: skeleton.rotation_of(bone, orientation) for bone in (arm.twist, arm.hand)})


def closed_hand(skeleton: Skeleton, side: str, closed: float = 1.0) -> dict[str, Quaternion]:
    """The finger rotations of a fist round a handle; `closed` below 1 opens it part of the way.
    Worked out from where the knuckles are, so it does not depend on how the finger bones are rolled."""
    along, across, palm_faces = hand_axes(skeleton, side)
    curls_about = along.cross(palm_faces)           # turning about this brings a fingertip towards the palm
    rotations = {}
    for finger in FINGERS:
        for joint, degrees in zip(JOINTS, FINGER_CURL):
            name = bone(side, f"Finger{finger}{joint}")
            rotations[name] = turned_about(skeleton, name, curls_about, closed * degrees)
    thumb_swings_about = along if side == "L" else -along
    thumb_curls_about = palm_faces if side == "R" else -palm_faces
    rotations[bone(side, "Finger0")] = turned_about(skeleton, bone(side, "Finger0"), thumb_swings_about, closed * THUMB_ACROSS)
    for joint, degrees in zip(JOINTS[1:], THUMB_CURL):
        name = bone(side, f"Finger0{joint}")
        rotations[name] = turned_about(skeleton, name, thumb_curls_about, closed * degrees)
    return rotations


def turned_about(skeleton: Skeleton, name: str, axis: Vector, degrees: float) -> Quaternion:
    """The bone's own rotation that turns it about an axis given in the character's space at rest."""
    return Quaternion(skeleton.rest[name].inverted() @ axis, radians(degrees))
