"""
Turning an actor's head towards something, on a pose of the motion library.
Recorded heads look wherever the recorded person looked; in a scene they have
to look at the other people in it.
"""

from math import radians

from mathutils import Vector

from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

HEAD = "Bip01 Head"
EYES_ABOVE_NECK = Vector((0.0, 0.0, 0.10))      # from the head's joint, at the top of the neck, to between the eyes
TURNS_AT_MOST = radians(55.0)                   # further than this from where the body has it, a head does not turn


def looking_at(skeleton: Skeleton, pose: Pose, point: Vector, share: float = 1.0) -> Pose:
    """The pose with the head turned towards a point of the space the pose is in: all the way, or a share of it."""
    orientation = skeleton.orientations(pose)
    eyes = skeleton.positions(orientation, pose.hips_position)[HEAD] + EYES_ABOVE_NECK
    faces = skeleton.turn_of(HEAD, orientation) @ skeleton.ahead
    wanted = (Vector(point) - eyes).normalized()
    off_by = faces.angle(wanted)
    if off_by < 1e-4:
        return pose
    turn = faces.rotation_difference(faces.slerp(wanted, share * min(1.0, TURNS_AT_MOST / off_by)))
    orientation[HEAD] = turn.to_matrix() @ orientation[HEAD]
    return pose.with_rotations({HEAD: skeleton.rotation_of(HEAD, orientation)})
