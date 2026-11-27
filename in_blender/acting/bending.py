"""
Small turns laid over a pose of the motion library: a back that curls a little
further, a head that ducks, an arm drawn in. What a flinch, a tremble and a
struggle are made of.
"""

from math import radians

from mathutils import Matrix, Quaternion, Vector

from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

# Axes in the character's own space at rest: turning about TO_THE_LEFT leans a part forward,
# about UPWARDS turns it to the character's left, about AHEAD tips it to the character's right.
AHEAD, TO_THE_LEFT, UPWARDS = Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0))


def bent(skeleton: Skeleton, pose: Pose, bends: list[tuple[str, Vector, float]]) -> Pose:
    """The pose with bones turned further on their parents: each bend is (bone, the axis it turns
    about as that axis lies in the bone at rest, degrees). Right for a trunk and a head, whose
    own sideways axis stays sideways however they are bent."""
    rotations = dict(pose.rotations)
    for bone, axis, degrees in bends:
        own_axis = skeleton.rest[bone].inverted() @ axis
        rotations[bone] = rotations[bone] @ Quaternion(own_axis, radians(degrees))
    return Pose(rotations, pose.hips_position, pose.hips_orientation)


def swung(skeleton: Skeleton, pose: Pose, swings: list[tuple[str, Vector, float]]) -> Pose:
    """The pose with bones turned about axes of the space the pose is in: each swing is (bone,
    axis, degrees). For limbs, which may point any way. What hangs on a bone goes with it; the
    bones named must not hang on one another."""
    orientation = skeleton.orientations(pose)
    turned = {}
    for bone, axis, degrees in swings:
        orientation[bone] = Matrix.Rotation(radians(degrees), 3, axis) @ orientation[bone]
        turned[bone] = skeleton.rotation_of(bone, orientation)
    return pose.with_rotations(turned)
