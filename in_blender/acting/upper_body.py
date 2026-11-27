"""
The trunk, arms and head of one pose on the hips and legs of another: how a
recorded gesture is made by someone who stands as he stands, and keeps his
feet where they are.
"""

from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

# How far each bone of the lower back goes over from the pose that stands to the other; all above them go all the way.
LOWER_BACK = {"Bip01 Spine": 1 / 3, "Bip01 Spine1": 2 / 3}
CHEST = "Bip01 Spine2"


def carried_by(skeleton: Skeleton, bone: str) -> set[str]:
    """A bone and every bone that hangs on it."""
    carried = {bone}
    for name in skeleton.names:             # parents come before children
        if skeleton.parent[name] in carried:
            carried.add(name)
    return carried


def with_upper_body(skeleton: Skeleton, stands: Pose, gestures: Pose) -> Pose:
    """The pose `stands` with its chest, arms and head as they are in the pose `gestures`, both in
    the space of the scene, and the lower back going over from the one to the other bone by bone."""
    orientation, gesture = skeleton.orientations(stands), skeleton.orientations(gestures)
    for bone, share in LOWER_BACK.items():
        between = orientation[bone].to_quaternion().slerp(gesture[bone].to_quaternion(), share)
        orientation[bone] = between.to_matrix()
    for bone in carried_by(skeleton, CHEST):
        orientation[bone] = gesture[bone]
    return skeleton.pose_of(orientation, stands.hips_position, skeleton.names)
