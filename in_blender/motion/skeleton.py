"""
A character's skeleton at rest, and the way from a pose as the library keeps it
(pose.py) to where every bone is, and back.

Motion is worked out in the character's own space, bone by bone: an
"orientation" is a bone's axes there (a 3x3 matrix), a "position" where the
bone begins. How far a bone has turned from rest is its orientation times its
rest orientation inverted; whatever hangs on the bone is carried by that turn.

Blender keys something else: each bone's rotation relative to its parent, and
a location for the few bones that leave their place on the parent. Those are
the hips, and the bones biped.HELD_BY names: they stay fixed to their parent's
parent, so their location undoes what the parent's turning would do to them.
"""

import math
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Quaternion, Vector

from in_blender.motion import biped
from in_blender.motion.pose import NOT_TURNED, UP, Pose

NOT_TURNED_MATRIX = Matrix.Identity(3)


@dataclass
class Skeleton:
    names: list[str]                    # parents before children
    parent: dict[str, str | None]
    rest: dict[str, Matrix]             # each bone's axes at rest
    head: dict[str, Vector]             # where each bone begins at rest
    hips: str
    held_by: dict[str, str]
    ahead: Vector                       # the way the character faces at rest, level

    @classmethod
    def of(cls, armature: bpy.types.Object) -> "Skeleton":
        bones = armature.data.bones
        parent = {bone.name: bone.parent.name if bone.parent else None for bone in bones}
        for name, holder in biped.HELD_BY.items():
            if parent[parent[name]] != holder:
                raise ValueError(f"{name} is held by {holder}, which should be its parent's parent")
        head = {bone.name: bone.head_local.copy() for bone in bones}
        to_the_left = head[biped.LEGS[0].thigh] - head[biped.LEGS[1].thigh]
        return cls(names=[bone.name for bone in bones], parent=parent,
                   rest={bone.name: bone.matrix_local.to_3x3() for bone in bones}, head=head,
                   hips=biped.HIPS, held_by=dict(biped.HELD_BY), ahead=to_the_left.cross(UP).normalized())

    def turn_of(self, name: str | None, orientation: dict[str, Matrix]) -> Matrix:
        """How far a bone has turned from rest, given its orientation now."""
        return orientation[name] @ self.rest[name].inverted() if name else NOT_TURNED_MATRIX

    def segment(self, start: str, end: str) -> Vector:
        return self.head[end] - self.head[start]

    def carrier(self, name: str) -> str | None:
        """The bone whose turning moves this one about."""
        return self.held_by.get(name, self.parent[name])

    def orientations(self, pose: Pose) -> dict[str, Matrix]:
        """Every bone's orientation in the space the pose is in."""
        orientation = {}
        for name in self.names:
            if name == self.hips:
                orientation[name] = pose.hips_orientation.to_matrix()
                continue
            on_parent = self.turn_of(self.parent[name], orientation) @ self.rest[name]
            own = pose.rotations.get(name)
            orientation[name] = on_parent @ own.to_matrix() if own is not None else on_parent
        return orientation

    def positions(self, orientation: dict[str, Matrix], hips_position: Vector) -> dict[str, Vector]:
        """Where every bone begins, given the orientations and where the hips bone is."""
        position = {}
        for name in self.names:
            carrier = self.carrier(name)
            if carrier is None:
                position[name] = hips_position.copy() if name == self.hips else self.head[name].copy()
            else:
                position[name] = position[carrier] + self.turn_of(carrier, orientation) @ self.segment(carrier, name)
        return position

    def pose_of(self, orientation: dict[str, Matrix], hips_position: Vector, bones: list[str]) -> Pose:
        """The pose that puts the named bones in these orientations."""
        rotations = {name: self.rotation_of(name, orientation) for name in bones if name != self.hips}
        return Pose(rotations, hips_position.copy(), orientation[self.hips].to_quaternion())

    def rotation_of(self, name: str, orientation: dict[str, Matrix]) -> Quaternion:
        """A bone's turn relative to its parent, given the orientations of both."""
        on_parent = self.turn_of(self.parent[name], orientation) @ self.rest[name]
        return (on_parent.inverted() @ orientation[name]).to_quaternion()

    def heading(self, pose: Pose) -> float:
        """The angle about the vertical of the way the hips face, in radians: 0 along +X."""
        faces = pose.hips_orientation.to_matrix() @ self.rest[self.hips].inverted() @ self.ahead
        return math.atan2(faces.y, faces.x)

    def bone_values(self, pose: Pose) -> tuple[dict[str, Quaternion], dict[str, Vector]]:
        """What Blender's pose bones are given for a pose in the armature's space: each bone's
        rotation, and a location for the hips and for the held bones."""
        hips_rest = self.rest[self.hips]
        rotations = {**pose.rotations, self.hips: hips_rest.to_quaternion().inverted() @ pose.hips_orientation}
        locations = {self.hips: hips_rest.inverted() @ (pose.hips_position - self.head[self.hips])}
        for name in self.held_by:
            locations[name] = self.held_location(name, pose.rotations.get(self.parent[name], NOT_TURNED))
        return rotations, locations

    def held_location(self, name: str, parent_rotation: Quaternion) -> Vector:
        """Where a held bone must be moved to, in its own rest axes, to stay on its parent's parent
        while its parent is turned by parent_rotation."""
        parent = self.parent[name]
        from_parent = self.segment(parent, name)
        parent_turn = self.rest[parent] @ parent_rotation.to_matrix() @ self.rest[parent].inverted()
        return self.rest[name].inverted() @ (parent_turn.inverted() @ from_parent - from_parent)
