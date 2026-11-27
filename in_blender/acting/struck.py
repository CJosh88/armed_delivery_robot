"""
The body of a blow: the trunk and arms of a recorded chop on the legs of the
stance.

The chops were mimed standing upright with the feet together. Here only what
is above the hips is theirs. The legs stay those of the stance, wide and bent,
and the hips are driven by the blow: the further the trunk bows, the further
they go forward over the front foot and down, and they come back and up as it
rears for the next; and the knees give as the bat comes down. The hips also tip and turn with the trunk, by a share, and
the bones of the back between them take up the rest.

Everything is worked out in the clips' own space, where a blow goes along +X.
"""

from dataclasses import dataclass
from math import atan2, degrees, radians

from mathutils import Matrix, Vector

from in_blender.motion.pose import UP, Pose
from in_blender.motion.skeleton import Skeleton

LOWER_BACK, MIDDLE_BACK, CHEST = "Bip01 Spine", "Bip01 Spine1", "Bip01 Spine2"
TO_THE_LEFT = Vector((0.0, 1.0, 0.0))       # turning about it tips what stands upright forward, along +X
# Metres the hips go for every degree the chest is bowed further than the stance has it: forward
# and down. And up, for every degree less.
FORWARD_A_DEGREE, DOWN_A_DEGREE, UP_A_DEGREE = 0.0042, 0.0020, 0.0015
FURTHEST_BACK, HIGHEST_UP = 0.07, 0.035     # metres the hips go back and up at the most as he rears
SINKS_INTO_BLOW = Vector((0.02, 0.0, -0.035))       # metres the hips go besides as the bat comes down: the knees give
HIPS_TIP_WITH_CHEST, HIPS_TURN_WITH_CHEST = 0.4, 0.35       # how much of the chest's tipping and turning the hips take part in
BOWS_AT_MOST, NEARS_LIMIT_OVER = 33.0, 6.0      # degrees forward that his chest tips at the most, and over which it nears that


@dataclass
class Bow:
    """How the trunk of a recorded chop is taken over: tipped so many degrees further forward than
    it was recorded, and turned so many to the left, towards where the blow is to land."""
    tipped: float = 0.0
    turned: float = 0.0


class Layers:
    """Which bones of the skeleton hang on the chest: neck and head, shoulders, arms and hands."""

    def __init__(self, skeleton: Skeleton):
        self.skeleton = skeleton
        self.above_chest = [name for name in skeleton.names if CHEST in self.line_of(name)[1:]]

    def line_of(self, name: str) -> list[str]:
        """A bone and all it hangs on, from itself upwards."""
        line = [name]
        while self.skeleton.parent[line[-1]]:
            line.append(self.skeleton.parent[line[-1]])
        return line


def over_stance(layers: Layers, stance: Pose, chop: Pose, bow: Bow, sunk: float = 0.0) -> Pose:
    """The trunk, head and arms of a chop's pose on the hips and legs of a pose of the stance, the
    knees given by so much of what they give under a blow (0 to 1). The feet are not where the
    stance had them any more: stand the result on its footing (planted_feet.py)."""
    skeleton = layers.skeleton
    below, above = skeleton.orientations(stance), skeleton.orientations(chop)
    carried = carrying(skeleton, bow, above[CHEST])
    chest = carried @ above[CHEST]
    bowed = tip_of(skeleton, chest) - tip_of(skeleton, below[CHEST])
    turned = heading_of(skeleton, chest) - heading_of(skeleton, below[CHEST])
    hips = tipping(HIPS_TIP_WITH_CHEST * bowed, turned=HIPS_TURN_WITH_CHEST * turned) @ below[skeleton.hips]
    # What takes the chop's hips to these, and what takes its chest to this one: the back between them goes part of each way.
    at_hips, at_chest = (hips @ above[skeleton.hips].inverted()).to_quaternion(), carried.to_quaternion()
    orientation = dict(below)
    orientation[skeleton.hips] = hips
    orientation[LOWER_BACK] = at_hips.slerp(at_chest, 1 / 3).to_matrix() @ above[LOWER_BACK]
    orientation[MIDDLE_BACK] = at_hips.slerp(at_chest, 2 / 3).to_matrix() @ above[MIDDLE_BACK]
    for name in [CHEST, *layers.above_chest]:
        orientation[name] = carried @ above[name]
    posed = [name for name in skeleton.names if name in stance.rotations or name in chop.rotations]
    return skeleton.pose_of(orientation, stance.hips_position + driven(bowed) + SINKS_INTO_BLOW * sunk, posed)


def carrying(skeleton: Skeleton, bow: Bow, chest: Matrix) -> Matrix:
    """What takes the chop's chest, and all that hangs on it, to where the blow has them: tipped and
    turned as the bow says, but never tipped too far over."""
    too_far = too_far_over(tip_of(skeleton, tipping(bow.tipped) @ chest))
    return tipping(bow.tipped - too_far, bow.turned)


def tipping(degrees_forward: float, turned: float = 0.0) -> Matrix:
    """Tips what stands upright so many degrees forward, along +X, and then turns it so many to the left."""
    return Matrix.Rotation(radians(turned), 3, "Z") @ Matrix.Rotation(radians(degrees_forward), 3, TO_THE_LEFT)


def too_far_over(tipped: float) -> float:
    """By how many degrees a chest tipped so far forward is tipped too far: he strikes at someone at
    his feet, with his hands kept back from them, and a trunk that bows as deep as the mime's would
    come down over his own fists. Nothing well short of the limit, all of the excess well beyond it."""
    beyond = tipped - BOWS_AT_MOST
    return (beyond + (beyond ** 2 + NEARS_LIMIT_OVER ** 2) ** 0.5) / 2


def driven(bowed: float) -> Vector:
    """How far the hips go from where the stance has them, for a chest bowed so many degrees
    further forward than the stance's (fewer: he rears up)."""
    if bowed >= 0.0:
        return Vector((FORWARD_A_DEGREE * bowed, 0.0, -DOWN_A_DEGREE * bowed))
    return Vector((max(FORWARD_A_DEGREE * bowed, -FURTHEST_BACK), 0.0, min(-UP_A_DEGREE * bowed, HIGHEST_UP)))


def tip_of(skeleton: Skeleton, chest: Matrix) -> float:
    """How far a chest is tipped forward, along +X, in degrees."""
    up = chest @ skeleton.rest[CHEST].inverted() @ UP
    return degrees(atan2(up.x, up.z))


def heading_of(skeleton: Skeleton, chest: Matrix) -> float:
    """The way a chest faces, in degrees to the left of +X."""
    faces = chest @ skeleton.rest[CHEST].inverted() @ skeleton.ahead
    return degrees(atan2(faces.y, faces.x))
