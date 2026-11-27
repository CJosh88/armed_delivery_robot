"""
The poses a session's state can name (people/poses.py), as poses of the motion
library, so that they can be mixed, cross-faded and keyed like any movement.

A pose that the replay has a movement for is a frame of that movement, so that
a session's single pictures and its replay show one man. MADE_OF_MOVEMENT says
which, and how each is made: by a function that is given the role's library,
the person as the state has them ("position", "yaw_degrees", "pose") and the
Setting, and returns the pose where the person is in the scene. To make
another pose out of movement, write such a function beside the movement it is
a frame of and name it there, saying whether both hands are on the bat in it.

Every other pose is still the one made by hand. Those differ from the
library's in one thing: a pose made by hand carries the thighs along with the
lowest spine bone, as Blender does; the library keeps them on the pelvis
(motion/biped.py). So the legs are bent again to put the feet back where the
pose made by hand has them.

as_pictured finishes a pose of movement for a single picture as finishing.py
finishes a replay: fists round the bat, both hands on it, head and eyes on
what he looks at.
"""

from dataclasses import dataclass, field
from math import radians
from typing import Callable

from mathutils import Vector

from in_blender.acting import beating_pictures
from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.finishing import HEAD_FOLLOWS, fists
from in_blender.acting.looking import looking_at
from in_blender.motion import biped, limb_fit
from in_blender.motion.library import Library
from in_blender.motion.pose import Placement, Pose
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.two_hands import TwoHandedGrip
from in_blender.people import poses, posing

EYES = ("Bip01 LEye", "Bip01 REye")
EYES_TURN_AT_MOST = radians(posing.EYES_TURN_AT_MOST)
# Frames since the bat was let go: by someone who holds it, and by someone who does not.
HELD_ALL_ALONG, LET_GO_LONG_AGO = -1e9, 1e9


@dataclass
class Setting:
    """What a pose made of movement may need to know of the scene it stands in. Points are of the scene."""
    guard: list[Ball] = field(default_factory=list)     # what a blow at the worker lands on: nothing without a worker
    robot_camera: Vector | None = None
    gripper: Vector | None = None       # the middle of the robot's jaws
    varies: int = 0             # differs from one picture to the next: which of several like frames is taken


@dataclass
class OfMovement:
    """How a pose is made out of movement, and what its hands do."""
    made_by: Callable[[Library, dict, Setting], Pose]
    both_hands: bool = True     # whether both hands are on the bat in it


MADE_OF_MOVEMENT = {("attacker", "bat_raised"): OfMovement(beating_pictures.standing_ready),
                    ("attacker", "bat_on_person"): OfMovement(beating_pictures.as_it_lands)}


def is_made_of_movement(role: str, name: str) -> bool:
    return (role, name) in MADE_OF_MOVEMENT


def standing_as(skeleton: Skeleton, parts: posing.Skeleton, role: str, person: dict,
                library: Library | None = None, setting: Setting | None = None) -> Pose:
    """The pose of a person of a scene state, where they are in the scene: a frame of their
    movement if the library is given and has one for the pose, else the pose made by hand."""
    if library and is_made_of_movement(role, person["pose"]):
        return MADE_OF_MOVEMENT[role, person["pose"]].made_by(library, person, setting or Setting())
    still = as_motion_pose(skeleton, poses.pose_for(role, person["pose"], parts))
    return Placement.at(person["position"], person["yaw_degrees"]).of(still)


def as_motion_pose(skeleton: Skeleton, still: posing.Pose) -> Pose:
    still = still.copy()
    posing.twist_forearms(still)
    orientation = {name: still.matrices[name].to_3x3() for name in skeleton.names}
    hips = still.matrices[skeleton.hips].translation.copy()
    position = skeleton.positions(orientation, hips)
    for leg in biped.LEGS:
        limb_fit.plant(skeleton, orientation, position, leg, still.matrices[leg.foot].translation)
    return skeleton.pose_of(orientation, hips, skeleton.names)


def as_pictured(skeleton: Skeleton, pose: Pose, person: dict, looks_at: Vector | None) -> Pose:
    """A pose of movement finished for a single picture of a person of a state: the fists closed
    round the bat if they hold it, both hands brought onto it if the pose has them there, head
    and eyes turned to what they look at."""
    both_hands = MADE_OF_MOVEMENT[person["role"], person["pose"]].both_hands
    let_go = HELD_ALL_ALONG if person.get("holds") == "bat" else LET_GO_LONG_AGO
    pose = pose.with_rotations(fists(skeleton, float(both_hands), let_go))
    if looks_at is not None:
        pose = looking_at(skeleton, pose, looks_at, HEAD_FOLLOWS)
    if both_hands:
        pose = TwoHandedGrip(skeleton).holding(pose)
    return pose if looks_at is None else with_eyes_on(skeleton, pose, looks_at)


def with_eyes_on(skeleton: Skeleton, pose: Pose, point: Vector) -> Pose:
    """The pose with both eyes turned to a point of the space it is in, as far as eyes turn in their sockets."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    turned = {}
    for eye in EYES:
        faces = skeleton.turn_of(eye, orientation) @ skeleton.ahead
        wanted = (point - position[eye]).normalized()
        share = min(1.0, EYES_TURN_AT_MOST / max(faces.angle(wanted), 1e-6))
        orientation[eye] = faces.rotation_difference(faces.slerp(wanted, share)).to_matrix() @ orientation[eye]
        turned[eye] = skeleton.rotation_of(eye, orientation)
    return pose.with_rotations(turned)
