"""
The beating as a session's single pictures show it (stills.py): frames of the
movement a replay plays. He stands, and strikes, in a picture as he does in a
replay.

A picture has no time in it, so a beating is begun for it, where the state has
the attacker and over the worker's guard as the picture has that, and one
moment of it is taken. Which moment of the stance's rocking, and which of the
blows, varies with the picture: no two pictures taken from different places
show the very same man.
"""

from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.beating import Beating
from in_blender.motion.library import Library
from in_blender.motion.pose import Pose

LANDS_AT = 1.0                  # seconds into a beating made for one picture at which its blow lands
BLOW_PICTURED = "full"
ROCKING_PICTURED = 8            # the moments of the stance's rocking that a picture of it is taken at


class Pictured:
    """What a Beating asks of its actor, for a single picture: nobody acts, and the worker's guard
    is where the picture has it."""

    def __init__(self, library: Library, guard: list[Ball]):
        self.library, self.skeleton, self.worker, self.guard = library, library.skeleton, None, guard

    def guard_at(self, seconds: float) -> list[Ball]:
        return self.guard


def standing_ready(library: Library, person: dict, setting) -> Pose:
    """The attacker standing with the bat cocked: the stance, as a replay has it between two blows."""
    beating = Beating(Pictured(library, setting.guard))
    beating.take_stand(person, 0.0)
    return beating.stand.pose_at(beating.stance.rocks_every * (setting.varies % ROCKING_PICTURED) / ROCKING_PICTURED)


def as_it_lands(library: Library, person: dict, setting) -> Pose:
    """The attacker as his blow lands on the worker's guard, where the picture has that."""
    beating = Beating(Pictured(library, setting.guard))
    beating.take_stand(person, 0.0)
    beating.struck = setting.varies
    beating.lay_down({"name": "strikes_person", "mark": LANDS_AT, "blow": BLOW_PICTURED})
    return beating.stand.pose_at(LANDS_AT)
