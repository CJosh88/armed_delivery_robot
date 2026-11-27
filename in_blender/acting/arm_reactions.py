"""
What the attacker does when the robot's arm comes at him while he is on guard:
taking its push in the chest without giving ground, and getting his arms out
of the way of its gripper.

Both are laid over the stance, which carries on underneath with its feet where
they are. A push knocks his chest back and his hips after it, and he comes
back against it like a weight on a spring. From a grab he rears back out of
reach as the jaws come up, his hips and his back going away from them, and
comes forward again once they have shut on nothing. The stance itself raises
the bat and turns a shoulder away once in every round (fight_guard.py), and
robot_fight.py has that round begin as the arm sets out.
"""

from math import cos, exp, pi

from mathutils import Vector

from in_blender.acting.bending import TO_THE_LEFT, bent
from in_blender.acting.out_of_stance import feet_of, standing_on
from in_blender.acting.take import Movement
from in_blender.motion.pose import Pose, eased

SPINE = ("Bip01 Spine", "Bip01 Spine1", "Bip01 Spine2")
# A push in the chest: how far it knocks the hips back (metres) and bends the back (degrees a bone),
# how soon that has set in, how fast it dies away and how long one swing of the coming back takes (seconds).
KNOCKED_BACK, BENT_BACK = 0.07, 6.0
SETS_IN, DIES_IN, SWINGS_IN = 0.085, 0.16, 0.42
# Out of a grab: how far the hips go back (metres) and the back bends away (degrees a bone), how
# long before the jaws snap he starts, how long he stays out of reach after it and how long he takes to come back (seconds).
# The jaws stay where his fists were for a quarter of a second after they snap, and his next blow
# may begin half a second after it: he comes back in between.
REARS_BACK, BENDS_AWAY = 0.16, 7.0
REARS_FOR, STAYS_AWAY, COMES_BACK_IN = 0.45, 0.22, 0.26


def pushed(skeleton, standing: Movement, lands: float, away: Vector) -> Movement:
    """The stance as a push that lands at that moment knocks it about: `away` is the way the
    push goes, level. The feet stay where the stance has them."""
    return lambda seconds: leaning(skeleton, standing(seconds), away * KNOCKED_BACK, BENT_BACK, recoil(seconds - lands))


def reared_back(skeleton, standing: Movement, snaps: float, away: Vector) -> Movement:
    """The stance as he rears back from a gripper whose jaws snap shut at that moment: `away`
    is the way from the gripper to him, level. The feet stay where the stance has them."""
    def out_of_reach(seconds: float) -> float:
        if seconds <= snaps + STAYS_AWAY:
            return eased(min(1.0, max(0.0, (seconds - snaps + REARS_FOR) / REARS_FOR)))
        return 1.0 - eased(min(1.0, (seconds - snaps - STAYS_AWAY) / COMES_BACK_IN))
    return lambda seconds: leaning(skeleton, standing(seconds), away * REARS_BACK, BENDS_AWAY, out_of_reach(seconds))


def leaning(skeleton, stands: Pose, moved: Vector, bent_back: float, share: float) -> Pose:
    """A pose of the stance with the hips moved and the back bent backwards, each by a share of
    so much (degrees for each bone of the back), and both feet left where they stand."""
    arched = bent(skeleton, stands, [(bone, TO_THE_LEFT, -bent_back * share) for bone in SPINE])
    shifted = Pose(arched.rotations, stands.hips_position + moved * share, stands.hips_orientation)
    return standing_on(skeleton, shifted, feet_of(skeleton, stands))


def recoil(since: float) -> float:
    """How far a push that landed so many seconds ago has knocked him: 0 before it, 1 at its
    furthest, a little the other way as he comes back against it, and then at rest."""
    if since <= 0.0:
        return 0.0
    if since <= SETS_IN:
        return eased(since / SETS_IN)
    later = since - SETS_IN
    return exp(-later / DIES_IN) * cos(pi * later / SWINGS_IN)
