"""
The upper body of one pose on the legs of another, on poses of the motion
library: a blow struck out of a stance without the feet leaving it, and arms
that spring back off what they hit while the legs stand as they stood.

A pose keeps each bone's turn on its parent, so trunk, head and arms can be
taken from another pose bone by bone. Whatever is then done to the hips, the
legs are bent again to leave both feet exactly where the stance has them.
"""

from math import exp

from mathutils import Matrix, Quaternion, Vector

from in_blender.acting.take import Movement
from in_blender.motion import biped, limb_fit
from in_blender.motion.pose import UP, Pose, mix
from in_blender.motion.skeleton import Skeleton

TRUNK = ["Bip01 Spine", "Bip01 Spine1", "Bip01 Spine2", "Bip01 Neck", "Bip01 Head"]
SHOULDERS = ["Bip01 L Clavicle", "Bip01 R Clavicle"]
ARMS = [bone for arm in biped.ARMS for bone in (arm.upper, arm.forearm, arm.twist, arm.hand)]
UPPER_BODY = TRUNK + SHOULDERS + ARMS
LEG_STRAIGHTENS_TO = 0.97       # of its full length: the hips come down before a leg is stretched further
# Off what it has hit a bat springs back the way it came: arms and trunk go so far towards a pose
# they came through, most of it within so many seconds.
SPRINGS_BACK, SPRINGS_IN = 0.45, 0.045

Feet = dict[biped.Leg, tuple[Vector, Matrix, Matrix]]       # for each leg: where its ankle is, how its foot and toes are turned


def with_upper_body(pose: Pose, other: Pose, share: float = 1.0) -> Pose:
    """The pose with trunk, head and arms turned as another pose has them, or a share of the way there."""
    towards = mix(pose, other, share).rotations
    return pose.with_rotations({bone: towards[bone] for bone in UPPER_BODY})


def sprung_back(struck: Pose, came_from: Pose, landed: float) -> Movement:
    """The pose a blow was stopped in at that moment, its arms and trunk thrown back towards a
    pose it came through: fast at first, as a bat comes off what it has hit, and only a part of the way."""
    sprung = lambda seconds: SPRINGS_BACK * (1.0 - exp(-max(seconds - landed, 0.0) / SPRINGS_IN))
    return lambda seconds: with_upper_body(struck, came_from, sprung(seconds))


def on_the_legs_of(skeleton: Skeleton, stands: Pose, strikes: Pose, turned: float = 0.0, moved: Vector = Vector()) -> Pose:
    """The pose `stands` with trunk, head and arms as `strikes` has them, its hips turned so many
    radians to the left and moved by so much, and both feet left where they stand."""
    hips = Quaternion(UP, turned) @ stands.hips_orientation
    struck = Pose({**stands.rotations, **{bone: strikes.rotations[bone] for bone in UPPER_BODY}},
                  stands.hips_position + moved, hips)
    return standing_on(skeleton, struck, feet_of(skeleton, stands))


def feet_of(skeleton: Skeleton, pose: Pose) -> Feet:
    """Where a pose has its feet."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    return {leg: (position[leg.foot], orientation[leg.foot], orientation[leg.toes]) for leg in biped.LEGS}


def standing_on(skeleton: Skeleton, pose: Pose, feet: Feet) -> Pose:
    """The pose with both feet put where they are given, its legs bent again to suit. The hips
    come down as far as the legs need to reach."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    sinks = max(out_of_reach(skeleton, position, leg, ankle) for leg, (ankle, _, _) in feet.items())
    hips = pose.hips_position - Vector((0.0, 0.0, sinks))
    position = skeleton.positions(orientation, hips)
    again = {}
    for leg, (ankle, foot, toes) in feet.items():
        orientation[leg.foot], orientation[leg.toes] = foot, toes
        limb_fit.plant(skeleton, orientation, position, leg, ankle)
        again.update({bone: skeleton.rotation_of(bone, orientation) for bone in (leg.thigh, leg.calf, leg.foot, leg.toes)})
    return Pose({**pose.rotations, **again}, hips, pose.hips_orientation)


def out_of_reach(skeleton: Skeleton, position: dict[str, Vector], leg: biped.Leg, ankle: Vector) -> float:
    """How far the hips have to come down for a leg to have its ankle at that place without being stretched."""
    longest = (skeleton.segment(leg.thigh, leg.calf).length + skeleton.segment(leg.calf, leg.foot).length) * LEG_STRAIGHTENS_TO
    hip = position[leg.thigh]
    level = Vector((ankle.x - hip.x, ankle.y - hip.y)).length
    return max(0.0, (hip.z - ankle.z) - max(longest ** 2 - level ** 2, 0.0) ** 0.5)
