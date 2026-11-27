"""
One person of the scene: a body on a skeleton, read from the built file
(built_file.py), that can be put somewhere, posed, given a face and given
something to hold.

Every setter changes the character now, and takes an optional frame: with a
frame, the change is also recorded as a keyframe there, which is how a shot is
made (the frame may be a fraction).

    place(position, yaw_degrees, frame=None)        feet at [x, y] on the floor, facing yaw (0 east, 90 north)
    hide(hidden, frame=None)
    set_pose(pose, frame=None)                      a Pose made with posing.py, starting from new_pose()
    set_expression(name, amount=1.0, frame=None)    one of expressions.EXPRESSIONS
    hold(thing, hand="R", frame=None)               an object in the fist; hold(None) lets go of it
    bone(part)                                      the Blender pose bone of a part, for anything else

load_characters(scene, roles) brings in the characters of a scenario's roles.
"""

import math

import bpy
from mathutils import Vector

from in_blender.people import built_file, holding, posing
from in_blender.people.expressions import EXPRESSIONS
from in_blender.robot_motion import shortest_turn

FRAMES_TO_OPEN_A_HAND = 3.0


def load_characters(scene: bpy.types.Scene, roles: list[str]) -> dict[str, "Character"]:
    """The characters of the roles a scenario needs ("attacker", "victim": see cast.py), brought into the scene."""
    return {role: Character(scene, role) for role in roles}


class Character:
    def __init__(self, scene: bpy.types.Scene, role: str):
        self.role = role
        self.armature, self.body = built_file.load(scene, role)
        self.skeleton = posing.Skeleton(self.armature)
        self.grips = {side: holding.add_grip(scene, self.armature, self.skeleton, side) for side in "LR"}
        self.held = {}              # side -> the object held in that hand
        self.pose = self.new_pose()
        self.yaw = None             # degrees, counted on past 180 so that turns go the short way
        self.keyed = {}             # bone -> its rotation at the last keyframe, to keep the next one on the same side

    def place(self, position: list[float], yaw_degrees: float, frame: float | None = None) -> None:
        self.yaw = yaw_degrees if self.yaw is None else self.yaw + shortest_turn(self.yaw, yaw_degrees)
        self.armature.location = (position[0], position[1], 0.0)
        self.armature.rotation_euler = (0.0, 0.0, math.radians(self.yaw))
        if frame is not None:
            self.armature.keyframe_insert("location", frame=frame)
            self.armature.keyframe_insert("rotation_euler", frame=frame)

    def hide(self, hidden: bool, frame: float | None = None) -> None:
        """Hides the body, and whatever is in its hands, from the render."""
        for thing in (self.body, *self.held.values()):
            thing.hide_render = hidden
            if frame is not None:
                thing.keyframe_insert("hide_render", frame=frame)

    def bone(self, part: str) -> bpy.types.PoseBone:
        return self.armature.pose.bones[self.skeleton.parts[part]]

    def new_pose(self) -> posing.Pose:
        """The rest pose, to be worked into a pose with posing.py."""
        return posing.Pose(self.skeleton)

    def in_own_frame(self, point: list[float]) -> Vector:
        """A point [x, y, z] of the scene as seen from where the character now stands: the frame posing.py works in."""
        return self.armature.matrix_basis.inverted() @ Vector(point)

    def set_pose(self, pose: posing.Pose, frame: float | None = None) -> None:
        """A hand that holds something stays closed round it, whatever the pose says of its fingers."""
        self.pose = pose
        as_held = pose.copy()
        for side in self.held:
            holding.close_fist(as_held, side)
        self.set_bones(as_held, list(self.skeleton.rest), frame)

    def set_bones(self, pose: posing.Pose, bones: list[str], frame: float | None) -> None:
        posing.twist_forearms(pose)
        local = pose.local()
        for name in bones:
            bone, rotation = self.armature.pose.bones[name], local[name].to_quaternion()
            # A rotation can be written in two ways, q and -q. Going from one to the other between
            # two keyframes would send the bone the long way round.
            if frame is not None and rotation.dot(self.keyed.get(name, rotation)) < 0.0:
                rotation.negate()
            bone.location, bone.rotation_quaternion = local[name].translation, rotation
            if frame is not None:
                self.keyed[name] = rotation
                bone.keyframe_insert("rotation_quaternion", frame=frame)
                if bone.parent is None:
                    bone.keyframe_insert("location", frame=frame)

    def set_expression(self, name: str, amount: float = 1.0, frame: float | None = None) -> None:
        """The face of one expression, wholly (amount 1) or in part. It replaces the face before it."""
        wanted = EXPRESSIONS[name]
        shapes = self.body.data.shape_keys.key_blocks
        for shape in {shape for expression in EXPRESSIONS.values() for shape in expression}:
            shapes[shape].value = amount * wanted.get(shape, 0.0)
            if frame is not None:
                shapes[shape].keyframe_insert("value", frame=frame)

    def hold(self, thing: bpy.types.Object | None, hand: str = "R", frame: float | None = None) -> None:
        """Puts a thing in the fist of that hand, the fingers closed round it: the thing's own origin
        in the middle of the fist, its +Z coming out on the thumb's side, its +X pointing where the
        knuckles point. hold(None) lets go: the thing stays where the hand left it, and the hand opens.
        In a shot, set the pose of a frame before changing what is held at that frame."""
        was_held = self.held.get(hand)
        if was_held is not None and was_held is not thing:
            holding.let_go(self.held.pop(hand), self.grips[hand], frame)
            self.open_hand(hand, frame)
        if thing is not None:
            # Fastened again even if already held: a shot must know of the hold from this frame on.
            holding.fasten(thing, self.grips[hand], frame)
            self.held[hand] = thing
            fist = self.pose.copy()
            holding.close_fist(fist, hand)
            self.set_bones(fist, self.finger_bones(hand), frame)

    def open_hand(self, hand: str, frame: float | None) -> None:
        """Back to the fingers of the pose. In a shot the hand is still a fist at the frame it
        lets go, and has opened a few frames later."""
        if frame is not None:
            for name in self.finger_bones(hand):
                self.armature.pose.bones[name].keyframe_insert("rotation_quaternion", frame=frame)
            frame += FRAMES_TO_OPEN_A_HAND
        self.set_bones(self.pose.copy(), self.finger_bones(hand), frame)

    def finger_bones(self, hand: str) -> list[str]:
        return [self.skeleton.parts[part] for part in holding.finger_parts(hand)]

    def lowest_point(self) -> float:
        """How far above the floor (or, negative, below it) the lowest point of the body is, as it is posed now."""
        bpy.context.view_layer.update()
        posed = self.body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return min((posed.matrix_world @ vertex.co).z for vertex in posed.data.vertices)
