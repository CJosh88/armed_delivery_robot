"""
A pose of a character as the motion library keeps it, and what is done with
poses by plain arithmetic: mixing two of them, and moving one to another place
on the floor.

A Pose is each bone's turn relative to its parent, plus where the hips are and
how they are turned in the space the pose is in. The poses of a clip are in the
clip's own space: it starts over the origin and heads along +X. A Placement
moves a pose to where the character is in a scene.
"""

import math
from dataclasses import dataclass

from mathutils import Quaternion, Vector

UP = Vector((0.0, 0.0, 1.0))
NOT_TURNED = Quaternion()


@dataclass
class Pose:
    rotations: dict[str, Quaternion]   # every posed bone but the hips: its turn relative to its parent
    hips_position: Vector              # where the hips bone begins
    hips_orientation: Quaternion       # the hips bone's axes

    def with_rotations(self, more: dict[str, Quaternion]) -> "Pose":
        """The same pose with some bones turned differently, or more bones posed: fingers, a breath."""
        return Pose({**self.rotations, **more}, self.hips_position, self.hips_orientation)


@dataclass
class Placement:
    """Where a clip's own origin is put: turned about the vertical, then moved along the floor."""
    turn: Quaternion
    move: Vector

    @classmethod
    def at(cls, position: tuple[float, float], heading_degrees: float) -> "Placement":
        """Standing at a point of the floor and heading that way: 0 is along +X, 90 along +Y."""
        return cls(Quaternion(UP, math.radians(heading_degrees)), Vector((position[0], position[1], 0.0)))

    def of(self, pose: Pose) -> Pose:
        return Pose(pose.rotations, self.turn @ pose.hips_position + self.move, self.turn @ pose.hips_orientation)

    def then(self, later: "Placement") -> "Placement":
        """The placement that does `later` first and this one after it: a clip placed within a placed clip."""
        return Placement(self.turn @ later.turn, self.turn @ later.move + self.move)


HERE = Placement(Quaternion(), Vector())


def mix(first: Pose, second: Pose, weight: float) -> Pose:
    """Between two poses: weight 0 is the first, 1 the second. A bone only one of them poses is at rest in the other."""
    bones = first.rotations.keys() | second.rotations.keys()
    return Pose(rotations={bone: first.rotations.get(bone, NOT_TURNED).slerp(second.rotations.get(bone, NOT_TURNED), weight)
                           for bone in bones},
                hips_position=first.hips_position.lerp(second.hips_position, weight),
                hips_orientation=first.hips_orientation.slerp(second.hips_orientation, weight))


def with_parts(pose: Pose, other: Pose, bones: list[str]) -> Pose:
    """The pose with the named bones turned as they are in another pose: the arms and head of
    someone shielding their head, say, on the body of someone sitting."""
    return pose.with_rotations({bone: other.rotations[bone] for bone in bones})


def eased(progress: float) -> float:
    """0 to 1 with a gentle start and finish."""
    return progress * progress * (3.0 - 2.0 * progress)
