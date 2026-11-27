"""
How a hand holds a thing: where the thing sits in the fist, how the fingers
close round it, and how the thing is made to follow the hand and let go again.

A held thing is not hung on the hand. It keeps its own place in the scene and
follows a point fixed in the hand (the grip) for as long as its hold is on. So
within one shot it can be held, dropped and lie on the floor, and the moment it
changes hands is a keyframe like any other.
"""

import bpy
from mathutils import Matrix, Vector

from in_blender.people import posing

# How a hand closes round a handle about three centimetres thick: degrees at every finger joint, and of the thumb.
FIST_DEGREES, FIST_THUMB_DEGREES = 62.0, 30.0
# A handle lies in the fist this far in front of the knuckles' joints, on the palm's side.
HANDLE_IN_FRONT_OF_KNUCKLES = 0.030
FINGERS, JOINTS = range(5), range(3)
FISTS_APART = 0.09              # metres between the middles of two fists side by side on one handle
FITTING_ROUNDS = 4              # of moving the wrist until the fist is where it should be


def finger_parts(side: str) -> list[str]:
    return [f"finger{finger}{joint}.{side}" for finger in FINGERS for joint in JOINTS]


def close_fist(pose: posing.Pose, side: str) -> None:
    """The fingers of one hand, from whatever shape they are in, to a fist."""
    skeleton = pose.skeleton
    # First back to the open hand of the rest pose, carried along to where the hand is now.
    hand_moved = pose.matrices[skeleton.parts[f"hand.{side}"]] @ skeleton.rest[skeleton.parts[f"hand.{side}"]].inverted()
    for part in finger_parts(side):
        pose.matrices[skeleton.parts[part]] = hand_moved @ skeleton.rest[skeleton.parts[part]]
    posing.curl_fingers(pose, side, FIST_DEGREES, FIST_THUMB_DEGREES)


def fist_middle(pose: posing.Pose, side: str) -> Vector:
    """Where the middle of a handle lies in a fist, as the hand is posed now."""
    return pose.joint(f"finger20.{side}") + posing.palm_faces(pose, side) * HANDLE_IN_FRONT_OF_KNUCKLES


def bring_fist(pose: posing.Pose, side: str, point: Vector, handle_points: Vector, bend_towards: Vector) -> None:
    """Bends an arm so that a handle in its fist passes through a point and points along
    handle_points. The wrist is put at the point and then moved, a few times over, by as much as
    the middle of the fist is still off."""
    wrist = Vector(point)
    for _ in range(FITTING_ROUNDS):
        posing.reach(pose, posing.ARM, side, wrist, bend_towards)
        posing.aim_grip(pose, side, handle_points)
        wrist += Vector(point) - fist_middle(pose, side)


def add_grip(scene: bpy.types.Scene, armature: bpy.types.Object, skeleton: posing.Skeleton, side: str) -> bpy.types.Object:
    """An empty fixed in a hand where the middle of its fist is: its +Z comes out of the fist on
    the thumb's side, its +X points where the knuckles point."""
    grip = bpy.data.objects.new(f"{armature.name} grip {side}", None)
    scene.collection.objects.link(grip)
    hand = armature.data.bones[skeleton.parts[f"hand.{side}"]]
    grip.parent, grip.parent_type, grip.parent_bone = armature, "BONE", hand.name
    # What hangs on a bone hangs on its far end.
    bone_end = hand.matrix_local @ Matrix.Translation((0.0, hand.length, 0.0))
    grip.matrix_basis = bone_end.inverted() @ grip_at_rest(posing.Pose(skeleton), side)
    return grip


def grip_at_rest(rest: posing.Pose, side: str) -> Matrix:
    knuckles_point = rest.joint(f"finger20.{side}") - rest.joint(f"hand.{side}")
    middle = rest.joint(f"finger20.{side}") + posing.palm_faces(rest, side) * HANDLE_IN_FRONT_OF_KNUCKLES
    z_x_y = posing.axes(posing.grip_points(rest, side), knuckles_point)
    return Matrix.Translation(middle) @ Matrix((z_x_y.col[1], z_x_y.col[2], z_x_y.col[0])).transposed().to_4x4()


def fasten(thing: bpy.types.Object, grip: bpy.types.Object, frame: float | None) -> None:
    """From now, or from this frame of a shot, the thing goes wherever the grip goes."""
    hold = thing.constraints.get(grip.name) or thing.constraints.new("COPY_TRANSFORMS")
    hold.name, hold.target = grip.name, grip
    switch(thing, hold, 1.0, frame)


def let_go(thing: bpy.types.Object, grip: bpy.types.Object, frame: float | None) -> None:
    """From now, or from this frame of a shot, the thing is on its own again, at first where the hand left it."""
    bpy.context.view_layer.update()
    left_at = grip.matrix_world.copy()
    switch(thing, thing.constraints[grip.name], 0.0, frame)
    thing.matrix_world = left_at
    if frame is not None:
        thing.keyframe_insert("location", frame=frame)
        thing.keyframe_insert("rotation_euler", frame=frame)


def switch(thing: bpy.types.Object, hold: bpy.types.Constraint, influence: float, frame: float | None) -> None:
    hold.influence = influence
    if frame is None:
        return
    hold.keyframe_insert("influence", frame=frame)
    # A hold is on or off: it must not fade over the frames between two keyframes.
    for curve in thing.animation_data.action.fcurves:
        if curve.data_path.endswith("influence"):
            for point in curve.keyframe_points:
                point.interpolation = "CONSTANT"
