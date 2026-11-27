"""
The posing toolkit: a pose is made by saying where a wrist or an ankle should
be, which way an elbow or a knee should point, and how far a part should turn.

Everything is in the character's own frame, the same as the robot's: metres
from the point on the floor between the feet, x ahead, y to the character's
left, z up. A pose therefore does not depend on where the character stands
(Character.in_own_frame brings a point of the scene into that frame).

A Pose (pose.py) holds where every bone is. It starts as the rest pose and is
changed by the functions below; a part that is moved takes along everything
that hangs on it. Nothing in Blender changes until the pose is given to a
character (Character.set_pose), which can also record it as a keyframe: so a
movement is made by working out a pose for each moment that matters and keying
it there. blend gives the poses in between two poses.

Parts are named pelvis, spine, chest, upper_chest, neck, head, jaw and, with .L
or .R after them, eye, clavicle, upper_arm, forearm, hand, thigh, calf, foot, toe
and finger<f><j>: finger 0 is the thumb and 4 the little finger, joint 0 the
knuckle. On this skeleton the thighs hang on the spine and the shoulders on the
neck: pose the trunk first and the limbs after it, and turn the head, not the neck.
"""

import math

from mathutils import Matrix, Vector

from in_blender.people.pose import Pose, Skeleton, blend  # noqa: F401

FORWARD, BACK = Vector((1.0, 0.0, 0.0)), Vector((-1.0, 0.0, 0.0))
LEFT, RIGHT = Vector((0.0, 1.0, 0.0)), Vector((0.0, -1.0, 0.0))
UP, DOWN = Vector((0.0, 0.0, 1.0)), Vector((0.0, 0.0, -1.0))
OUTWARDS = {"L": LEFT, "R": RIGHT}          # away from the body, for each side

ARM = ("upper_arm", "forearm", "hand")      # the three joints of a limb: shoulder, elbow, wrist
LEG = ("thigh", "calf", "foot")             # hip, knee, ankle
FOUR_FINGERS, JOINTS_OF_A_FINGER = range(1, 5), range(3)
THUMB_SHARES = (1.0, 0.5, 0.5)              # a thumb moves mostly at its base
ALMOST_STRAIGHT = 0.999                     # a limb reaching for a point too far away stops this short of straight
EYES_TURN_AT_MOST = 20.0                    # degrees an eye turns in its socket before the iris goes under a lid


def turn(pose: Pose, part: str, axis: Vector, degrees: float) -> None:
    """Turns a part about an axis through its joint. By the right-hand rule, turning about LEFT
    leans a standing part forward, and turning about UP turns it to the character's left."""
    pose.turn_about_joint(part, Matrix.Rotation(math.radians(degrees), 3, axis))


def swing(pose: Pose, part: str, points_now: Vector, should_point: Vector) -> None:
    """Turns a part about its joint, the shortest way, so that something fixed in it that points
    along points_now ends up pointing along should_point."""
    pose.turn_about_joint(part, points_now.rotation_difference(Vector(should_point).normalized()).to_matrix())


def shift(pose: Pose, part: str, offset: Vector) -> None:
    pose.move(part, Matrix.Translation(offset))


def reach(pose: Pose, limb: tuple[str, str, str], side: str, target: Vector, bend_towards: Vector) -> None:
    """Puts a wrist or an ankle at target, with the elbow or knee pushed towards bend_towards.
    The upper bone is twisted so that the middle joint bends about its own hinge, not sideways.
    A target out of reach is reached towards, as far as the limb goes."""
    skeleton = pose.skeleton
    upper, lower, end = (f"{part}.{side}" for part in limb)
    rest_upper = skeleton.rest_joint(lower) - skeleton.rest_joint(upper)
    rest_lower = skeleton.rest_joint(end) - skeleton.rest_joint(lower)
    # The limbs are modelled a little bent, which shows the axis the elbow or knee bends about.
    rest_hinge = rest_upper.cross(rest_lower)
    root = pose.joint(upper)
    middle, reached = middle_joint(root, Vector(target), rest_upper.length, rest_lower.length, Vector(bend_towards))
    hinge = (middle - root).cross(reached - middle)
    orient(pose, upper, rest_upper, rest_hinge, middle - root, hinge)
    orient(pose, lower, rest_lower, rest_hinge, reached - middle, hinge)


def reach_with_forearm(pose: Pose, side: str, target: Vector, bend_towards: Vector, share: float) -> None:
    """Puts a point of the forearm at target: the point `share` of the way from the elbow to the
    wrist, which is where something that grips the forearm has it. The elbow is pushed towards
    bend_towards. A target out of reach is reached towards, as far as the arm goes."""
    skeleton = pose.skeleton
    shoulder, elbow, wrist = (f"{part}.{side}" for part in ARM)
    upper = (skeleton.rest_joint(elbow) - skeleton.rest_joint(shoulder)).length
    lower = (skeleton.rest_joint(wrist) - skeleton.rest_joint(elbow)).length
    root = pose.joint(shoulder)
    middle, gripped = middle_joint(root, Vector(target), upper, lower * share, Vector(bend_towards))
    reach(pose, ARM, side, middle + (gripped - middle).normalized() * lower, bend_towards=middle - root)


def middle_joint(root: Vector, target: Vector, upper: float, lower: float, bend_towards: Vector) -> tuple[Vector, Vector]:
    """Where the elbow (or knee) and the wrist (or ankle) end up when a two-bone limb reaches from root for target."""
    distance = min((target - root).length, (upper + lower) * ALMOST_STRAIGHT)
    distance = max(distance, abs(upper - lower) / ALMOST_STRAIGHT)
    along = (target - root).normalized()
    to_middle = (upper ** 2 - lower ** 2 + distance ** 2) / (2 * distance)
    out = math.sqrt(max(upper ** 2 - to_middle ** 2, 0.0))
    sideways = (bend_towards - bend_towards.project(along)).normalized()
    return root + along * to_middle + sideways * out, root + along * distance


def axes(along: Vector, side: Vector) -> Matrix:
    """Three perpendicular unit axes as the columns of a matrix: along, the part of side square to it, and their cross."""
    along = along.normalized()
    side = (side - side.project(along)).normalized()
    return Matrix((along, side, along.cross(side))).transposed()


def orient(pose: Pose, part: str, rest_along: Vector, rest_hinge: Vector, along: Vector, hinge: Vector) -> None:
    """Turns a part about its joint so that what pointed along rest_along at rest points along `along`,
    and what lay along rest_hinge lies along `hinge`."""
    skeleton = pose.skeleton
    wanted = axes(along, hinge) @ axes(rest_along, rest_hinge).transposed() @ skeleton.rest[skeleton.parts[part]].to_3x3()
    now = pose.matrices[skeleton.parts[part]].to_3x3()
    pose.turn_about_joint(part, wanted @ now.inverted())


def knuckles(pose: Pose, side: str) -> dict[str, Vector]:
    """The wrist and three knuckles of a hand, from which its directions are worked out."""
    return {part: pose.joint(f"{part}.{side}") for part in ("hand", "finger10", "finger20", "finger40")}


def palm_faces(pose: Pose, side: str) -> Vector:
    """The direction the palm of a hand faces."""
    joints = knuckles(pose, side)
    along, across = joints["finger20"] - joints["hand"], joints["finger10"] - joints["finger40"]
    return (along.cross(across) if side == "L" else across.cross(along)).normalized()


def grip_points(pose: Pose, side: str) -> Vector:
    """The way a stick held in the fist points: from the little finger's knuckle to the index finger's."""
    joints = knuckles(pose, side)
    return (joints["finger10"] - joints["finger40"]).normalized()


def curl_fingers(pose: Pose, side: str, degrees: float, thumb_degrees: float = 0.0) -> None:
    """Closes a hand: every finger joint bends by `degrees` about the line of the knuckles, and
    the thumb swings across the palm. 0 is the open hand of the rest pose, about 70 a fist."""
    joints = knuckles(pose, side)
    handed = 1.0 if side == "L" else -1.0
    knuckle_line = (joints["finger40"] - joints["finger10"]).normalized() * handed
    along_hand = (joints["finger20"] - joints["hand"]).normalized() * handed
    for finger in FOUR_FINGERS:
        for joint in JOINTS_OF_A_FINGER:
            turn(pose, f"finger{finger}{joint}.{side}", knuckle_line, degrees)
    for joint, share in enumerate(THUMB_SHARES):
        turn(pose, f"finger0{joint}.{side}", along_hand, thumb_degrees * share)


def angle_about(axis: Vector, start: Vector, end: Vector) -> float:
    """Degrees to turn about axis to bring start as near to end as turning about that axis can."""
    flat_start, flat_end = (vector - vector.project(axis) for vector in (start, end))
    sign = 1.0 if flat_start.cross(flat_end).dot(axis) >= 0 else -1.0
    return sign * math.degrees(flat_start.angle(flat_end))


def forearm_axis(pose: Pose, side: str) -> Vector:
    return (pose.joint(f"hand.{side}") - pose.joint(f"forearm.{side}")).normalized()


def turn_palm(pose: Pose, side: str, towards: Vector) -> None:
    """Rolls the hand over, about the length of the forearm, until the palm faces `towards` as nearly as it can."""
    axis = forearm_axis(pose, side)
    turn(pose, f"hand.{side}", axis, angle_about(axis, palm_faces(pose, side), towards))


def aim_grip(pose: Pose, side: str, direction: Vector) -> None:
    """Turns the hand so that a stick held in the fist points along direction. Rolling the hand
    over about the length of the forearm does most of it; bending the wrist does the rest."""
    axis = forearm_axis(pose, side)
    turn(pose, f"hand.{side}", axis, angle_about(axis, grip_points(pose, side), direction))
    swing(pose, f"hand.{side}", grip_points(pose, side), direction)


def point_hand(pose: Pose, side: str, fingers: Vector, palm: Vector) -> None:
    """Turns the hand at the wrist so that its fingers point along `fingers` and its palm faces
    `palm`, as nearly as it can while square to the fingers."""
    hand_points = pose.joint(f"finger20.{side}") - pose.joint(f"hand.{side}")
    pose.turn_about_joint(f"hand.{side}", axes(fingers, palm) @ axes(hand_points, palm_faces(pose, side)).transposed())


def twist_forearms(pose: Pose) -> None:
    """Turns the twist bone of each forearm as far as the hand is rolled over, so that the forearm's
    skin twists along its length (build/twist.py). Character.set_pose does this for every pose."""
    skeleton = pose.skeleton
    for side in "LR":
        axis = forearm_axis(pose, side)
        knuckle_line = skeleton.rest_joint(f"finger10.{side}") - skeleton.rest_joint(f"finger40.{side}")
        roll = angle_about(axis, pose.turned(f"forearm.{side}") @ knuckle_line, pose.turned(f"hand.{side}") @ knuckle_line)
        elbow = Matrix.Translation(pose.joint(f"forearm.{side}"))
        rolled = elbow @ Matrix.Rotation(math.radians(roll), 4, axis) @ elbow.inverted()
        pose.matrices[skeleton.parts[f"forearm_twist.{side}"]] = rolled @ pose.matrices[skeleton.parts[f"forearm.{side}"]]


def level_foot(pose: Pose, side: str, toes_out_degrees: float = 0.0) -> None:
    """Sole flat on the floor, toes pointing as at rest or turned outwards by so many degrees.
    A leg that has been posed leaves its foot tilted with the shin."""
    outwards = Matrix.Rotation(math.radians(toes_out_degrees if side == "L" else -toes_out_degrees), 3, "Z")
    pose.turn_about_joint(f"foot.{side}", outwards @ pose.turned(f"foot.{side}").inverted())


def faces(pose: Pose, part: str) -> Vector:
    """The direction in which a part faces now that faces FORWARD at rest: the head, an eye."""
    return pose.turned(part) @ FORWARD


def look_at(pose: Pose, point: Vector, head_share: float = 1.0) -> None:
    """Turns the head towards a point, and the eyes in it. With a head_share below 1 the head goes
    only that part of the way and the eyes do the rest, as far as eyes turn."""
    turn_towards(pose, "head", point, head_share)
    for side in "LR":
        eye = f"eye.{side}"
        off_by = faces(pose, eye).angle(Vector(point) - pose.joint(eye))
        turn_towards(pose, eye, point, min(1.0, math.radians(EYES_TURN_AT_MOST) / max(off_by, 1e-6)))


def turn_towards(pose: Pose, part: str, point: Vector, share: float) -> None:
    now = faces(pose, part)
    wanted = (Vector(point) - pose.joint(part)).normalized()
    swing(pose, part, now, now.slerp(wanted, share))
