"""
Both fists on a bat whose direction is given.

two_hands.py lays the handle the way the two recorded hands would have it on
average. But the recorded people held an axe that was not there, or a stool by
its legs, and their hands say little of where a bat would point: copied, it
dangles tip down in front of the face, swings round the body or lies across
the back of the neck. Here the fists stay where the recording has them, midway
between the two recorded hands (or are put where they are asked to be), and
the handle through them points the way it is told to; both arms are bent again
to hold it so, and no elbow is folded shut.
"""

from mathutils import Matrix, Vector

from in_blender.motion import grip as fist_grip
from in_blender.motion import limb_fit
from in_blender.motion.pose import UP, Pose
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.two_hands import FISTS_APART, SIDES, TOWARDS_FAR_END, TwoHandedGrip

CHEST = "Bip01 Spine2"
ROUNDS_OF_ROLLING = 2           # of rolling a hand about the handle and bending its arm again to suit
KEEPS_FROM_SHOULDER, COMES_OFF_OVER = 0.27, 0.04    # metres from a shoulder that its fist keeps, and over which it is eased off
ELBOW_OUT, ELBOW_AHEAD = 0.7, 0.2       # which way an elbow goes, for each metre down the chest: out to its side, and ahead


def held_along(grip: TwoHandedGrip, pose: Pose, handle_points: Vector, midway: Vector | None = None) -> Pose:
    """The pose with both fists on a handle that points along handle_points (a direction of the
    space the pose is in, one long). The handle passes midway between the two fists as they are,
    or through `midway` if that is given."""
    skeleton = grip.skeleton
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    if midway is None:
        midway = sum((grip.fist(side, orientation, position)[0] for side in SIDES), Vector()) / len(SIDES)
    along_handle = {side: TOWARDS_FAR_END[side] * FISTS_APART * handle_points for side in SIDES}
    for side in SIDES:
        midway = midway + off_shoulder(position[grip.arms[side].upper], midway + along_handle[side])
    again = {}
    for side in SIDES:
        arm = grip.arms[side]
        put_in_line(grip, side, orientation, position, midway + along_handle[side], handle_points)
        limb_fit.roll_forearm_with_hand(skeleton, orientation, position, arm)
        again.update({bone: skeleton.rotation_of(bone, orientation) for bone in (arm.upper, arm.forearm, arm.twist, arm.hand)})
    return pose.with_rotations(again)


def off_shoulder(shoulder: Vector, fist: Vector) -> Vector:
    """How far a fist has to be moved to keep its distance from its own shoulder: an elbow folds
    only so far, and a fist brought nearer than that would have the forearm inside the upper arm."""
    away = fist - shoulder
    short = KEEPS_FROM_SHOULDER - away.length
    kept = (short + (short ** 2 + COMES_OFF_OVER ** 2) ** 0.5) / 2      # nothing far off, all of what is short close in
    return away.normalized() * kept


def put_in_line(grip: TwoHandedGrip, side: str, orientation: dict[str, Matrix], position: dict[str, Vector],
                fist: Vector, handle_points: Vector) -> None:
    """One fist put at a point of the handle, the hand rolled about the handle until it lies in line
    with its forearm as nearly as the handle lets it: a recorded hand turned the shortest way onto
    a handle it never held may end up bent right back on its wrist."""
    skeleton, arm = grip.skeleton, grip.arms[side]
    along_hand = fist_grip.hand_axes(skeleton, side)[0]
    put(grip, side, orientation, position, fist, handle_points)
    for _ in range(ROUNDS_OF_ROLLING):
        forearm = position[arm.hand] - position[arm.forearm]
        roll = limb_fit.angle_about(handle_points, skeleton.turn_of(arm.hand, orientation) @ along_hand, forearm)
        orientation[arm.hand] = Matrix.Rotation(roll, 3, handle_points) @ orientation[arm.hand]
        put(grip, side, orientation, position, fist, handle_points)


def put(grip: TwoHandedGrip, side: str, orientation: dict[str, Matrix], position: dict[str, Vector],
        fist: Vector, handle_points: Vector) -> None:
    """Bends one arm and turns its hand so that the fist is at a point of the handle, as
    two_hands.put does; but the elbow goes where the elbow of someone holding a bat is, down and
    out from the chest, wherever the recorded arm had it. A recorded arm brought to a handle far
    from where its hand was may fold with its elbow up behind the back."""
    skeleton, arm = grip.skeleton, grip.arms[side]
    fist_from_wrist, points_now = grip.in_hand[side]
    onto_handle = (skeleton.turn_of(arm.hand, orientation) @ points_now).rotation_difference(handle_points)
    turned = onto_handle.to_matrix() @ orientation[arm.hand]
    wrist = fist - turned @ skeleton.rest[arm.hand].inverted() @ fist_from_wrist
    limb = (arm.upper, arm.forearm, arm.hand)
    outwards = UP.cross(skeleton.ahead) * (1.0 if side == "L" else -1.0)
    elbow_towards = skeleton.turn_of(CHEST, orientation) @ (-UP + ELBOW_OUT * outwards + ELBOW_AHEAD * skeleton.ahead)
    limb_fit.reach(orientation, position, limb, wrist, elbow_towards)
    limb_fit.bend_about_own_hinge(skeleton, orientation, position, limb)
    orientation[arm.hand] = turned


def as_asked(grip: TwoHandedGrip, pose: Pose, points: list[float], moved: list[float] | None) -> Pose:
    """The pose with the bat held as a clip of the clip list asks (bat_points, fists_moved): both
    are given as so much ahead, to the left and up of the chest."""
    midway = midway_between_fists(grip, pose) + from_chest(grip.skeleton, pose, moved or (0.0, 0.0, 0.0), one_long=False)
    return held_along(grip, pose, from_chest(grip.skeleton, pose, points), midway)


def midway_between_fists(grip: TwoHandedGrip, pose: Pose) -> Vector:
    """The point midway between the middles of the two fists of a pose, in the space the pose is in."""
    orientation = grip.skeleton.orientations(pose)
    position = grip.skeleton.positions(orientation, pose.hips_position)
    return sum((grip.fist(side, orientation, position)[0] for side in SIDES), Vector()) / len(SIDES)


def from_chest(skeleton: Skeleton, pose: Pose, ahead_left_up: tuple[float, float, float], one_long: bool = True) -> Vector:
    """What is given as so much ahead, to the left and up of the chest, as it lies in the space
    the pose is in: a direction, one long, or a shift of that many metres."""
    ahead, to_the_left, up = ahead_left_up
    at_rest = skeleton.ahead * ahead + UP.cross(skeleton.ahead) * to_the_left + UP * up
    in_pose = skeleton.turn_of(CHEST, skeleton.orientations(pose)) @ at_rest
    return in_pose.normalized() if one_long else in_pose
