"""
A recorded movement the other way round, left for right: steps that begin
with the right foot, made of a recording that begins with the left.

A pose is mirrored bone by bone: each bone is turned as the bone of the other
side is turned, seen in a mirror that stands along the way the movement heads.
The characters are the same on both sides at rest, near enough for this.
"""

from dataclasses import replace

from mathutils import Matrix, Vector

from in_blender.motion import biped
from in_blender.motion.library import Clip
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

ACROSS = Matrix.Diagonal((1.0, -1.0, 1.0))      # left for right, for a movement that heads along +X


def the_other_way_round(skeleton: Skeleton, clip: Clip, but_for: tuple[str, ...] = ()) -> Clip:
    """The clip with left and right changed over. It heads the way it headed. The bones named are
    left turned on their parents as recorded: the arms, of someone who carries a thing in one hand."""
    poses = [mirrored(skeleton, pose).with_rotations({bone: pose.rotations[bone] for bone in but_for}) for pose in clip.poses]
    return replace(clip, poses=poses, travel=ACROSS @ clip.travel, turns=-clip.turns)


def mirrored(skeleton: Skeleton, pose: Pose) -> Pose:
    """A pose of a movement that heads along +X, with left and right changed over."""
    orientation = skeleton.orientations(pose)
    at_rest = mirror_across(skeleton.head[biped.LEGS[0].thigh] - skeleton.head[biped.LEGS[1].thigh])
    turned = {name: ACROSS @ skeleton.turn_of(other_side(name), orientation) @ at_rest @ skeleton.rest[name]
              for name in skeleton.names}
    return skeleton.pose_of(turned, ACROSS @ pose.hips_position, skeleton.names)


def other_side(name: str) -> str:
    """The bone of the other side of the body: itself for a bone of the middle."""
    for side, other in ((" L ", " R "), (" R ", " L ")):
        if side in name:
            return name.replace(side, other)
    return name


def mirror_across(normal: Vector) -> Matrix:
    """What a mirror does whose face that direction stands on."""
    x, y, z = normal.normalized()
    return Matrix(((1 - 2 * x * x, -2 * x * y, -2 * x * z), (-2 * x * y, 1 - 2 * y * y, -2 * y * z), (-2 * x * z, -2 * y * z, 1 - 2 * z * z)))
