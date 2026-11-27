"""
The attacker's part in a replay: every cue of his track (src/director.py) acted
out with the motion library, one after another, into one take.

    beating.py        strikes_person, shoves_arm_aside, strikes_robot_arm
    robot_fight.py    holds_ground, strikes_robot, swings_and_misses, twists_free
    shouting.py       shouts_at_robot
    on_guard.py       faces_robot
    shoved.py         staggers_back, staggers
    thrown_down.py    is_thrown_down
    walking_back.py   walks, comes_at_robot
    held.py           is_caught, struggles, breaks_free_and_strikes, gives_up, stands_subdued
    leaving.py        backs_away_and_runs, and any other cue with a way out
    shot_down.py      is_shot
    spraying.py       sprays: the graffiti scenario's man with the can, who takes every other cue as the attacker does
    down_the_wall.py  is_shot and is_thrown_down for someone with a wall behind the way he falls
    fallback.py       every other cue: from its "from" pose to its "to" pose

Each of them carries the take on from wherever it has got to, to the end of
its cue or a little past it, and says what the hands and the eyes do meanwhile:
both_hands (on the bat) and looks_at (a point of the scene for a moment in
seconds). finishing.py lays the rest over the finished take.

The worker's poses are made after the attacker's take, since the blows move
him: beating.py asks the worker where his guard is as each blow comes down,
and tells him of it as it lands.
"""

import math
from functools import partial

from in_blender.acting import (down_the_wall, fallback, leaving, on_guard, shot_down, shouting, shoved, spraying, stills,
                               thrown_down, walking_back)
from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.beating import Beating
from in_blender.acting.finishing import finished
from in_blender.acting.held import Held
from in_blender.acting.robot_fight import RobotFight
from in_blender.acting.take import Take
from in_blender.motion import library
from in_blender.motion.pose import Pose

ROLE = "attacker"
# Cues in which the bat is dropped at the mark; any other drops it as People.play does.
LET_GO_AT_MARK = ("gives_up", "is_shot", "is_thrown_down")
NO_BAT = -1.0                           # what bat_held_until gives for someone who holds none


class Attacker:
    def __init__(self, character, around, fps: int, worker=None):
        """worker is the Worker (worker.py) his blows are for, if there is one in the shot."""
        self.character, self.around, self.fps = character, around, fps
        self.library = library.load(character.armature, ROLE)
        self.skeleton = self.library.skeleton
        self.worker = worker
        self.worker_head = worker.hat_at if worker else None       # the hard hat he looks at, at any moment
        self.take = None

    def guard_at(self, seconds: float) -> list[Ball]:
        """What a blow at the worker lands on at that moment (worker.guard): nothing without a worker."""
        return self.worker.guard_at(seconds) if self.worker else []

    def still(self, person: dict) -> Pose:
        if "sprays_at" in person:       # the graffiti scenario's man at his wall: a pose made for where his can is
            return spraying.as_he_sprays(self, person, self.take.seconds if self.take else 0.0)
        return stills.standing_as(self.skeleton, self.character.skeleton, ROLE, person, self.library,
                                  stills.Setting(self.guard_at(0.0)))

    def act(self, clips: list[dict]) -> list[Pose]:
        """A pose for every frame of the shot."""
        beating, fight = Beating(self), RobotFight(self)
        hold = Held(self, fight)
        acts = {"strikes_person": beating.strike, "shoves_arm_aside": beating.shove, "strikes_robot_arm": beating.shove,
                "holds_ground": fight.holds_ground, "strikes_robot": fight.strikes, "swings_and_misses": fight.misses,
                "twists_free": fight.twists_free,
                "is_caught": hold.is_caught, "struggles": hold.struggles, "breaks_free_and_strikes": hold.breaks_free,
                "gives_up": hold.gives_up, "backs_away_and_runs": partial(leaving.leaves, self),
                "is_shot": partial(shot_down.is_shot, self),
                "shouts_at_robot": partial(shouting.shouts_at_robot, self), "walks": partial(walking_back.walks, self),
                "comes_at_robot": partial(walking_back.walks, self, looks_at=self.around.camera),
                "faces_robot": partial(on_guard.watches_robot, self),
                "staggers_back": partial(shoved.staggers_back, self), "staggers": partial(shoved.staggers, self),
                "is_thrown_down": partial(thrown_down.is_thrown_down, self), "stands_subdued": hold.stands_subdued,
                "sprays": partial(spraying.sprays, self)}
        opens_with_a_blow = clips[0]["name"] in ("strikes_person", "shoves_arm_aside")
        first = beating.opening(clips[0]["from"]) if opens_with_a_blow else self.still(clips[0]["from"])
        self.take = Take(self.skeleton, self.fps, first, both_hands=opens_with_a_blow, looks_at=self.worker_head)
        at_a_wall = {"is_shot": partial(down_the_wall.is_shot, self),
                     "is_thrown_down": partial(down_the_wall.is_thrown_down, self)}
        for cue, following in zip(clips, clips[1:] + [None]):
            act = at_a_wall if cue["name"] in at_a_wall and down_the_wall.ends_at_a_wall(cue) else acts
            act.get(cue["name"], partial(fallback.pose_to_pose, self))(cue, following)
        self.take.hold(self.around.seconds)
        return finished(self, self.take, bat_held_until(clips))


def bat_held_until(clips: list[dict]) -> float:
    """The moment the attacker lets go of the bat: NO_BAT if he has none as the shot starts,
    infinity if he never lets go of it."""
    if clips[0]["from"].get("holds") != "bat":
        return NO_BAT
    for cue in clips:
        if cue.get("drops", {}).get("what") == "bat":
            if cue["name"] in LET_GO_AT_MARK:
                return cue["mark"]
            return cue["start"] + leaving.DROPS_BAT_AFTER if "path" in cue else cue["end"]
    return math.inf
