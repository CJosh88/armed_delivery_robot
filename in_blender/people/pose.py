"""
A pose: where every bone of one character is, in the character's own frame
(metres from the point on the floor between the feet, x ahead, y to the left, z
up). It is plain arithmetic on the skeleton as it is at rest: nothing in
Blender changes until the pose is given to a character (Character.set_pose).

posing.py is the toolkit that works a pose into shape.
"""

import bpy
from mathutils import Matrix, Vector


class Skeleton:
    """A character's bones at rest: which bone plays which part, what hangs on what, where each joint is."""

    def __init__(self, armature: bpy.types.Object):
        bones = armature.data.bones
        self.parts = dict(armature["parts"])            # part -> the name of its bone
        self.rest = {bone.name: bone.matrix_local.copy() for bone in bones}
        self.parent = {bone.name: bone.parent.name if bone.parent else None for bone in bones}
        self.order = sorted(self.rest, key=lambda name: len(bones[name].parent_recursive))      # parents first
        self.below = {bone.name: [bone.name] + [child.name for child in bone.children_recursive] for bone in bones}
        # Where each bone is at rest as seen from its parent.
        self.rest_in_parent = {name: self.rest[parent].inverted() @ self.rest[name] if parent else self.rest[name]
                               for name, parent in self.parent.items()}

    def rest_joint(self, part: str) -> Vector:
        return self.rest[self.parts[part]].translation.copy()


class Pose:
    """It starts as the rest pose: standing, the arms out and down in an A."""

    def __init__(self, skeleton: Skeleton):
        self.skeleton = skeleton
        self.matrices = {name: matrix.copy() for name, matrix in skeleton.rest.items()}

    def copy(self) -> "Pose":
        twin = Pose(self.skeleton)
        twin.matrices = {name: matrix.copy() for name, matrix in self.matrices.items()}
        return twin

    def joint(self, part: str) -> Vector:
        """Where the joint at the start of this part is now."""
        return self.matrices[self.skeleton.parts[part]].translation.copy()

    def move(self, part: str, transform: Matrix) -> None:
        """Moves a part, and all that hangs on it, as one rigid piece."""
        for name in self.skeleton.below[self.skeleton.parts[part]]:
            self.matrices[name] = transform @ self.matrices[name]

    def turn_about_joint(self, part: str, rotation: Matrix) -> None:
        pivot = Matrix.Translation(self.joint(part))
        self.move(part, pivot @ rotation.to_4x4() @ pivot.inverted())

    def turned(self, part: str) -> Matrix:
        """How far a part has turned from where it is at rest, as a rotation in the character's frame."""
        bone = self.skeleton.parts[part]
        return self.matrices[bone].to_3x3() @ self.skeleton.rest[bone].to_3x3().inverted()

    def local(self) -> dict[str, Matrix]:
        """Every bone's place as Blender stores it: by how much it has left its rest place on its parent."""
        skeleton = self.skeleton
        return {name: (self.matrices[parent] @ skeleton.rest_in_parent[name]).inverted() @ self.matrices[name]
                if parent else skeleton.rest[name].inverted() @ self.matrices[name]
                for name, parent in skeleton.parent.items()}

    @classmethod
    def from_local(cls, skeleton: Skeleton, local: dict[str, Matrix]) -> "Pose":
        pose = cls(skeleton)
        for name in skeleton.order:
            parent = skeleton.parent[name]
            on_parent = pose.matrices[parent] @ skeleton.rest_in_parent[name] if parent else skeleton.rest[name]
            pose.matrices[name] = on_parent @ local[name]
        return pose


def blend(first: Pose, second: Pose, share: float) -> Pose:
    """The pose that is `share` of the way from the first to the second, every joint turning the short way."""
    here, there = first.local(), second.local()
    between = {}
    for name in here:
        place = here[name].translation.lerp(there[name].translation, share)
        rotation = here[name].to_quaternion().slerp(there[name].to_quaternion(), share)
        between[name] = Matrix.LocRotScale(place, rotation, None)
    return Pose.from_local(first.skeleton, between)
