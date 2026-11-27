"""
The attacker's beating of the worker on the floor: how he strikes, at him or
at the robot's arm held out between the two.

He stands over the worker in his stance (standing_over.py, stance.py), and
every blow is struck from it and comes back into it (blows.py). A blow is
aimed at the worker's guard as it is when the blow lands, and stopped by it
or by what else is in the way (bat_lands.py); the worker is told of every blow
that reaches him (landing.py), and his guard gives way under the bat. Which
kind of blow each is, and when it lands, the cues say (rhythm.py).

A stand is kept until a cue has him somewhere else: in another cell, or after
something else that he did in between.

The cues come one at a time, but a blow begins before its cue does: the bat is
on its way up while the blow before is still being got over. So each blow is
laid down one cue ahead, as soon as the worker has taken the one before it.
"""

import math

from mathutils import Vector

from in_blender.acting import bat_lands, standing_over
from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.bat_lands import BARREL_FROM
from in_blender.acting.blow_body import Body, Hold
from in_blender.acting.blows import KINDS, Kind, Swing
from in_blender.acting.stance import Stance
from in_blender.acting.standing_over import aimed_at
from in_blender.acting.struck import Bow
from in_blender.motion.pose import Pose, eased

BLOW_CUES = ("strikes_person", "shoves_arm_aside", "strikes_robot_arm")
# The kind of blow that a cue is which does not say (rhythm.py says it for the blows at the worker).
KIND_OF = {"strikes_person": "quick", "shoves_arm_aside": "quick", "strikes_robot_arm": "full"}
LIES_LOW_BELOW, REACHES_LOW = 0.5, "full"       # metres above the floor: what lies lower is out of a quick chop's reach
GUARD_WITHOUT_WORKER = Vector((1.0, 0.0, 0.98))     # ahead, left, up of where he stands: what he aims at if nobody is there
FISTS_AND_ALL = 0.0             # the robot's arm is struck with whatever meets it first, the fists too
ARM_RADIUS = 0.07               # metres round the robot's gripper and wrist
JOINS_FOR = 0.33                # seconds of the fade into the stance out of what he did before
LOOKS_ROUND_OVER = 0.25         # seconds over which his eyes go from one thing to the next
GLANCES_AFTER = 0.3             # seconds after a blow has landed that he may look round at the robot,
GLANCES_FOR_AT_LEAST, GLANCES_FOR_AT_MOST = 0.3, 0.55       # for so long, if the next blow leaves him that,
GLANCES_AT_ROBOT_WITHIN, GLANCES_EVERY = 3.2, 3             # if it is no further than so many metres; after every so many blows
STRUCK_FROM_BEFORE = 0.45       # seconds before a blow lands: the stance as it is then is the one the blow is struck from


class Beating:
    def __init__(self, actor):
        self.actor = actor
        self.hold = Hold(actor.skeleton)
        self.stance = Stance(actor.library)
        self.stand = None           # the stand he has taken
        self.stands_as = None       # where the cue that had him take it has him
        self.struck = 0             # how many blows he has laid down in all
        self.laid_down = set()      # the marks of the cues whose blows are laid down
        self.played_to = None       # the moment of the shot his beating has been played up to
        self.looks = []             # (since, what he looks at from then on)

    def opening(self, person: dict) -> Pose:
        """In the stance, as a shot that begins with the beating opens."""
        self.take_stand(person, 0.0)
        self.played_to = 0.0
        return self.stand.pose_at(0.0)

    def strike(self, cue: dict, following: dict | None) -> None:
        """A blow at the worker: at the cue's mark it lands on the forearms held over the hard hat,
        where they are by then, and drives them in."""
        self.act(cue, following, self.actor.worker_head)

    def shove(self, cue: dict, following: dict | None) -> None:
        """A blow that the robot's arm is in the way of: it comes down on the arm at the cue's mark,
        which is when the arm is driven aside (robot_body/arm_acts.py), and goes no further. The
        worker it was meant for ducks all the same."""
        hold = self.actor.around.gripper(cue["mark"])[0]
        self.act(cue, following, lambda seconds: hold)

    def act(self, cue: dict, following: dict | None, looks_at) -> None:
        if self.stands_as != where(cue["from"]) or self.played_to != self.actor.take.seconds:
            self.take_stand(cue["from"], self.actor.take.seconds)
        self.lay_down(cue)
        if looks_at:
            self.looks.append((self.actor.take.seconds, looks_at))
        if following and following["name"] in BLOW_CUES and where(following["from"]) == self.stands_as:
            self.lay_down(following)
            self.glance_at_robot(*self.stand.swings[-2:])
        # After the last cue of a shot he stands on to its end, alive, instead of being held in one pose.
        self.play(cue["end"] if following else self.actor.around.seconds)

    def glance_at_robot(self, struck: Swing, comes_next: Swing) -> None:
        """Between two blows that leave him the time, now and then, he looks round at the robot if
        it is near, and back at the worker before the bat goes up again."""
        since, until = struck.lands + GLANCES_AFTER, comes_next.starts - LOOKS_ROUND_OVER
        near = (self.actor.around.camera(since) - self.stand.standing.placement.move).length <= GLANCES_AT_ROBOT_WITHIN
        if until - since >= GLANCES_FOR_AT_LEAST and near and self.struck % GLANCES_EVERY == 0 and self.actor.worker_head:
            self.looks += [(since, self.actor.around.camera), (min(until, since + GLANCES_FOR_AT_MOST), self.actor.worker_head)]

    def take_stand(self, person: dict, seconds: float) -> None:
        """Takes the stand a cue or a state has him in: a beating of its own begins there."""
        self.stand = standing_over.taken(self.hold, self.stance, person, self.actor.guard_at(seconds), seconds)
        self.stands_as = where(person)
        self.laid_down.clear()

    def lay_down(self, cue: dict) -> None:
        """Lays down the blow of a cue, unless it is laid down already, to land at its mark: aimed at
        the worker's guard as it is then, stopped by that or by the robot's arm in its way. The
        worker is told of it."""
        lands, worker = cue["mark"], self.actor.worker
        if lands in self.laid_down:
            return
        guard = self.actor.guard_at(lands)
        arm = [] if cue["name"] == "strikes_person" else self.robot_arm_at(lands)
        target = aimed_at(arm or guard) if arm or guard else self.stand.standing.in_scene(GUARD_WITHOUT_WORKER)
        kind = KINDS[kind_of(cue, target)]
        body = self.body_of(kind, lands, target)
        swing = Swing(kind, body, lands, arm + guard, FISTS_AND_ALL if arm else BARREL_FROM,
                      gives_way=None if arm or not guard else self.actor.guard_at)
        if arm and worker:
            worker.is_spared(lands)
        elif guard and worker:
            worker.takes(bat_lands.as_taken(swing.blow, self.actor.skeleton, body.at, guard, swing.times.frames_a_second))
        self.stand.swings.append(swing)
        self.laid_down.add(lands)
        self.struck += 1

    def body_of(self, kind: Kind, lands: float, target: Vector) -> Body:
        """His body for a blow of a kind: the next of its clips, over the stance as he stands in
        it shortly before the blow lands, the trunk turned to where it is to land."""
        clip = self.actor.library[kind.clips[self.struck % len(kind.clips)]]
        ahead = self.stand.standing.from_here(target)
        bow = Bow(tipped=kind.tipped, turned=math.degrees(math.atan2(ahead.y, ahead.x)))
        return Body(self.hold, clip, self.stand.stance_at(lands - STRUCK_FROM_BEFORE), bow, self.stand.standing, target)

    def robot_arm_at(self, seconds: float) -> list[Ball]:
        """The robot's arm held out over the worker, as balls for the bat to land on."""
        hold, wrist = self.actor.around.gripper(seconds)
        return [Ball(hold, ARM_RADIUS), Ball((hold + wrist) / 2, ARM_RADIUS), Ball(wrist, ARM_RADIUS)]

    def play(self, until: float) -> None:
        """Carries the take on with the beating, out of whatever he did before if it was something else."""
        take = self.actor.take
        fade = 0 if self.played_to == take.seconds else round(JOINS_FOR * self.actor.fps)
        take.play(self.stand.pose_at, until, fade, both_hands=True, looks_at=self.looked_at if self.looks else None)
        self.played_to = take.seconds

    def looked_at(self, seconds: float) -> Vector:
        """The point he looks at: the last thing named, his eyes going over to it from the one before."""
        named = [look for look in self.looks if look[0] <= seconds] or self.looks[:1]
        since, now = named[-1]
        if len(named) < 2 or seconds - since >= LOOKS_ROUND_OVER:
            return now(seconds)
        return named[-2][1](seconds).lerp(now(seconds), eased((seconds - since) / LOOKS_ROUND_OVER))


def kind_of(cue: dict, target: Vector) -> str:
    """The kind of blow a cue's is: what the cue says, or what such a cue usually is; but what lies
    low, such as someone slumped on the floor, takes a blow that gets down to it."""
    kind = cue.get("blow", KIND_OF[cue["name"]])
    return REACHES_LOW if cue["name"] == "strikes_person" and kind == "quick" and target.z < LIES_LOW_BELOW else kind


def where(person: dict) -> tuple:
    return (*person["position"], person["yaw_degrees"])
