"""
Where the bat points through a blow.

The recorded people chopped with an axe that was not there: their hands say
where the fists go, not where a bat would point (motion/bat_hold.py). So the
bat's direction is laid down here, the same for every blow: cocked over the
right shoulder until the blow comes down; let go forward as the fists come
within the bat's reach of what the blow is aimed at, so that it is the barrel
that arrives there, and through it. In between it turns the short way, which
is the arc a swung bat makes. What the bat does once it has landed is the
blow's own business (blows.py).
"""

from mathutils import Vector

from in_blender.motion import bat_hold
from in_blender.motion.pose import Pose, eased
from in_blender.motion.skeleton import Skeleton

COCKED = (-0.38, -0.2, 0.9)     # ahead, to the left and up of the chest: as the stance has it (clips.json: bat_ready)
MEETS_TARGET_AT = 0.48          # metres beyond the fists: the place on the barrel that is brought down on the target
# The mime's arms go out straight ahead; someone striking at what sits at his feet keeps his fists
# this far short of it, or it would be the fists that land. They come up to that distance gently.
KEEPS_FISTS_SHORT_BY, COMES_UP_TO_IT_OVER = 0.45, 0.08
# About how low the fists come in a blow, how far beyond them the bat still hits, and the least they are kept short of a low target.
FISTS_COME_DOWN_TO, BAT_REACHES, OVER_IT_AT_LEAST = 0.8, 0.66, 0.15
FISTS_AHEAD_OF_HIM = 0.38       # metres ahead of where he stands that his fists are at the least, whatever is in front of him
GOES_THROUGH_BY = 0.10          # metres below the target that the bat is aimed at, so that it arrives and is stopped
# Until the fists are that near, the bat is aimed above the target by this much of what they are short:
# its far end reaches further than its barrel, and would get there first.
AIMS_HIGHER_BY = 3.0
# How far through the fall of the fists (0 at the top, 1 at their lowest) a blow is let go whatever its reach.
LET_GO_ANYWAY_FROM = 0.45


def let_go(fallen: float, far: float, near: float) -> float:
    """How far the bat has been let go forward on the way down: 0 cocked, 1 fully down. `fallen` is
    how far through their fall the fists are, `far` how far they were from the target at the top,
    `near` the nearest they have been to it since."""
    within_reach = eased(share((far - near) / max(far - MEETS_TARGET_AT, 1e-6)))
    return max(within_reach, anyway(fallen))


def anyway(fallen: float) -> float:
    """How far a blow is let go whether or not its fists have come within reach: what is too low or
    too far for the barrel is struck with the far end, as the fists come to their lowest."""
    return eased(share((fallen - LET_GO_ANYWAY_FROM) / (1.0 - LET_GO_ANYWAY_FROM)))


def kept_short(fists: Vector, target: Vector, towards: Vector, keeps: float) -> Vector:
    """Where his fists are, for hands that the chop has at `fists`: no nearer the target than
    `keeps`, along the level line `towards` it that the blow follows."""
    short_by = (target - fists).dot(towards)
    beyond = short_by - keeps
    kept = keeps + (beyond + (beyond ** 2 + COMES_UP_TO_IT_OVER ** 2) ** 0.5) / 2
    return fists - towards * (kept - short_by)


def keeps_short_by(target: Vector, ahead_of_him: float) -> float:
    """How far short of a target his fists are kept, level: what a bat needs; less for a target
    that lies low, such as someone slumped on the floor, which the bat only reaches from nearly
    above; and less for one so near, such as the robot's arm held out in front of him, that his
    fists would otherwise have to be behind his own chest. `ahead_of_him` is how far ahead of
    where he stands the target is."""
    below_fists = max(FISTS_COME_DOWN_TO - target.z, 0.0)
    over_low_target = max(max(BAT_REACHES ** 2 - below_fists ** 2, 0.0) ** 0.5, OVER_IT_AT_LEAST)
    return min(KEEPS_FISTS_SHORT_BY, over_low_target, max(ahead_of_him - FISTS_AHEAD_OF_HIM, OVER_IT_AT_LEAST))


def points(skeleton: Skeleton, pose: Pose, fists: Vector, target: Vector, let_go: float, fallen: float) -> Vector:
    """The way the bat points in a pose of a blow, in the space the pose is in: from cocked over the
    shoulder (let_go 0) to pointing from the fists through the target (1). `fallen` is how far
    through their fall the fists are."""
    cocked = bat_hold.from_chest(skeleton, pose, COCKED)
    short = max((target - fists).length - MEETS_TARGET_AT, 0.0) * (1.0 - anyway(fallen))
    through = (target + Vector((0.0, 0.0, AIMS_HIGHER_BY * short - GOES_THROUGH_BY)) - fists).normalized()
    return cocked.slerp(through, let_go)


def share(progress: float) -> float:
    return min(1.0, max(0.0, progress))
