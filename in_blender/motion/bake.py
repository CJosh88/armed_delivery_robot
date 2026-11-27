"""
The poses of a recorded clip on one character, standing on the character's
floor, its planted feet held still (pin_feet.py).

Where the floor is comes from the recording's planted feet (floor.py). Two
cases need the character's mesh instead:
  - nobody ever stands in the clip (sitting, lying): the whole clip is lifted or
    lowered by one amount, so that the body rests on the floor in a typical frame;
  - the body is on the floor in every frame but the recording's floor was not
    hard or level (a fall onto a mat): with `touching` each frame is lifted or
    lowered so that the lowest point of the body is on the floor.
"""

import bpy
import numpy as np
from mathutils import Vector

from in_blender.motion import keying, pin_feet
from in_blender.motion.pose import Pose
from in_blender.motion.retarget import Retargeter
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.source_clip import SourceClip
from in_blender.motion.two_hands import TwoHandedGrip

# The floor is put where the lowest point of the body is in a typical frame. Not the minimum: a heel
# digging in for one frame should sink a little rather than lift the whole clip off the floor.
FLOOR_PERCENTILE = 25
SMOOTHED_OVER = 5          # frames, for the frame-by-frame lift


def baked_poses(armature: bpy.types.Object, skeleton: Skeleton, clip: SourceClip, touching: bool = False,
                grip: TwoHandedGrip | None = None, grip_weights: list[float] | None = None, loops: bool = False) -> list[Pose]:
    """One pose per frame of the clip. The armature is used to try poses on its mesh, and is left in the last one."""
    retargeter = Retargeter(skeleton, clip, grip, grip_weights)
    poses = [retargeter.pose(frame) for frame in range(len(clip))]
    if clip.heights_from_floor and not touching:
        poses = pin_feet.pinned(skeleton, poses, Vector(clip.travel) * retargeter.scale if loops else None)
    if touching or not clip.heights_from_floor:
        lowest = [lowest_point(armature, skeleton, pose) for pose in poses]
        for pose, lift in zip(poses, lifts(lowest, every_frame=touching)):
            pose.hips_position.z += lift
    return poses


def lifts(lowest: list[float], every_frame: bool) -> list[float]:
    """How far to raise the character in each frame so that it rests on the floor."""
    if not every_frame:
        return [-float(np.percentile(lowest, FLOOR_PERCENTILE))] * len(lowest)
    padded = np.pad(lowest, SMOOTHED_OVER // 2, mode="edge")
    smoothed = np.convolve(padded, np.ones(SMOOTHED_OVER) / SMOOTHED_OVER, mode="valid")
    # Smoothing must not push the body under the floor in a frame where it comes down fast.
    return [-float(height) for height in np.minimum(smoothed, lowest)]


def lowest_point(armature: bpy.types.Object, skeleton: Skeleton, pose: Pose) -> float:
    """Height of the lowest point of the character's meshes in a pose, in the armature's space."""
    keying.apply(armature, skeleton, pose)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return min(lowest_vertex(armature, mesh.evaluated_get(depsgraph))
               for mesh in armature.children_recursive if mesh.type == "MESH")


def lowest_vertex(armature: bpy.types.Object, posed: bpy.types.Object) -> float:
    mesh = posed.to_mesh()
    points = np.empty(len(mesh.vertices) * 3)
    mesh.vertices.foreach_get("co", points)
    posed.to_mesh_clear()
    to_armature = np.array(armature.matrix_world.inverted() @ posed.matrix_world)
    return float((points.reshape(-1, 3) @ to_armature[2, :3] + to_armature[2, 3]).min())
