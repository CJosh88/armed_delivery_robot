"""
Poses written into Blender: onto an armature's bones for one moment, or as
keyframes, one on every frame. Keyframes are what a replay is rendered from,
and what Cycles needs to blur a movement: it asks where the bones are between
two frames.

The keys are written straight into the curves. Setting every bone and keying
it, frame after frame, gives the same result some hundred times more slowly.

The poses are in the armature's own space: either the armature stays at the
scene's origin and the poses say where the character is (pose.Placement), or
the armature is moved and the poses are left in their clip's space.
"""

import bpy
import numpy as np
from mathutils import Quaternion, Vector

from in_blender.motion.pose import NOT_TURNED, Pose
from in_blender.motion.skeleton import Skeleton

LINEAR = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value


def apply(armature: bpy.types.Object, skeleton: Skeleton, pose: Pose) -> None:
    """Puts the armature in the pose now. Bones the pose does not name stay as they are."""
    rotations, locations = skeleton.bone_values(pose)
    for bone, rotation in rotations.items():
        armature.pose.bones[bone].rotation_mode = "QUATERNION"
        armature.pose.bones[bone].rotation_quaternion = rotation
    for bone, location in locations.items():
        armature.pose.bones[bone].location = location


def key(armature: bpy.types.Object, skeleton: Skeleton, poses: list[Pose], first_frame: int = 1) -> bpy.types.Action:
    """Keys the poses onto the armature, one per frame from first_frame on. They go into the
    action the armature has (a new one if it has none) and replace what that held for the same
    bones; curves of anything else, such as the armature's own place, are left alone."""
    armature.animation_data_create()
    action = armature.animation_data.action or bpy.data.actions.new(f"{armature.name} motion")
    write(action, skeleton, poses, first_frame)
    armature.animation_data.action = action
    # An action made here has one slot; Blender does not always pick it by itself.
    armature.animation_data.action_slot = armature.animation_data.action_slot or action.slots[0]
    for bone in {skeleton.hips}.union(*(pose.rotations for pose in poses)):
        armature.pose.bones[bone].rotation_mode = "QUATERNION"
    return action


def write(action: bpy.types.Action, skeleton: Skeleton, poses: list[Pose], first_frame: int = 1) -> None:
    """Writes the poses into an action as one key per frame for every bone they pose."""
    frames = first_frame + np.arange(len(poses), dtype=float)
    for (bone, value), rows in tracks(skeleton, poses).items():
        path = f'pose.bones["{bone}"].{value}'
        for index, values in enumerate(rows.T):
            old = action.fcurves.find(path, index=index)
            if old:
                action.fcurves.remove(old)
            curve = action.fcurves.new(path, index=index, action_group=bone)
            curve.keyframe_points.add(len(frames))
            curve.keyframe_points.foreach_set("co", np.column_stack([frames, values]).ravel())
            curve.keyframe_points.foreach_set("interpolation", np.full(len(frames), LINEAR))
            curve.update()


def read(action: bpy.types.Action, skeleton: Skeleton) -> list[Pose]:
    """The poses an action holds, one per key: what write() wrote."""
    values: dict[tuple[str, str], dict[int, np.ndarray]] = {}
    for curve in action.fcurves:
        bone, value = curve.data_path.split('"')[1], curve.data_path.rpartition(".")[2]
        keys = np.empty(2 * len(curve.keyframe_points))
        curve.keyframe_points.foreach_get("co", keys)
        values.setdefault((bone, value), {})[curve.array_index] = keys[1::2]
    rows = {key: np.column_stack([channels[index] for index in sorted(channels)]) for key, channels in values.items()}
    turning = [bone for bone, value in rows if value == "rotation_quaternion" and bone != skeleton.hips]
    hips_rest, hips_head = skeleton.rest[skeleton.hips], skeleton.head[skeleton.hips]
    return [Pose(rotations={bone: Quaternion(rows[bone, "rotation_quaternion"][frame]) for bone in turning},
                 hips_position=hips_head + hips_rest @ Vector(rows[skeleton.hips, "location"][frame]),
                 hips_orientation=hips_rest.to_quaternion() @ Quaternion(rows[skeleton.hips, "rotation_quaternion"][frame]))
            for frame in range(len(rows[skeleton.hips, "location"]))]


def tracks(skeleton: Skeleton, poses: list[Pose]) -> dict[tuple[str, str], np.ndarray]:
    """(bone, "rotation_quaternion" or "location") -> one row of values per pose. A bone that only
    some of the poses name is at rest in the others."""
    values = [skeleton.bone_values(pose) for pose in poses]
    turning = sorted(set().union(*(rotations for rotations, _ in values)))
    moving = sorted(set().union(*(locations for _, locations in values)))
    found = {(bone, "rotation_quaternion"): on_one_side(np.array([tuple(rotations.get(bone, NOT_TURNED))
                                                                   for rotations, _ in values]))
             for bone in turning}
    found.update({(bone, "location"): np.array([tuple(locations[bone]) for _, locations in values]) for bone in moving})
    return found


def on_one_side(quaternions: np.ndarray) -> np.ndarray:
    """A quaternion and its negative are the same rotation. Each is given the sign nearer the
    frame before, so that nothing spins the long way round between two keys."""
    opposed = (quaternions[1:] * quaternions[:-1]).sum(axis=1) < 0.0
    quaternions[1:] *= np.cumprod(np.where(opposed, -1.0, 1.0))[:, None]
    return quaternions
