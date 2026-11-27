"""
How the blows that have landed on the worker run through his body in time.

A blow drives in what it lands on within a couple of frames. Each part of the
body then comes back at its own pace, like a weight on a spring that is not
quite damped: past where it was, once, and to rest. The arms are quick, the
trunk is slow, and the head stays low for a while. Some of every blow stays
for good: it leaves him a little further along the floor, away from the one
who strikes, and it is one more blow taken.

Everything here is numbers; knocked_about.py makes a pose of them.
"""

from dataclasses import dataclass, field
from math import cos, exp, pi, sin

from mathutils import Vector

from in_blender.acting.landing import HAT, LEFT_ARM, RIGHT_ARM, Landing
from in_blender.motion.pose import eased

SLOWER_WHEN_SPENT = 1.2         # how much longer, as a share, someone with no health left takes to come back from a blow
HEAD_STAYS_DOWN = 0.4           # of how far a blow knocks the head down: what is still there when the rest has come back
HEAD_COMES_UP_IN = 1.4          # seconds for that to die away
AWAY_FROM_ATTACKER = 0.6        # how much of a blow throws him away from the one who struck, whichever way the bat was going
ON_HIS_LEFT = {HAT: 0.0, LEFT_ARM: 1.0, RIGHT_ARM: -1.0}    # which side of him a blow on each part of the guard comes down on
SLIDES_FOR, SINKS_IN_FOR = 0.22, 0.5        # seconds a blow takes to shift him along the floor, and to count as taken
# Seconds after a blow at which a foot is drawn after the hips, and how long that takes. The feet take turns to go first.
FEET_FOLLOW_AFTER, FOOT_FOLLOWS_FOR = (0.32, 0.56), 0.3


@dataclass
class Recoil:
    """How one part of the body takes a blow, in seconds: driven as far as it goes in sets_in, then
    dying away in dies_in while it swings, back past rest after about half of swings_in."""
    sets_in: float
    dies_in: float
    swings_in: float

    def driven(self, since: float) -> float:
        """From 0 as the blow lands to 1 once it has set in."""
        return knocked(since / self.sets_in)

    def at(self, since: float, slowed: float = 1.0) -> float:
        """0 at rest, 1 as far as the blow drives it, below 0 while it is back past rest. The way
        back takes `slowed` times as long."""
        if since <= self.sets_in:
            return self.driven(since)
        later = (since - self.sets_in) / slowed
        swing = pi * later / self.swings_in
        # The sine makes it leave its furthest point gently, as something let go, not thrown back.
        return exp(-later / self.dies_in) * (cos(swing) + sin(swing) * self.swings_in / (pi * self.dies_in))


ARMS = Recoil(sets_in=0.085, dies_in=0.20, swings_in=0.30)
TRUNK = Recoil(sets_in=0.17, dies_in=0.26, swings_in=0.52)
HEAD = Recoil(sets_in=0.07, dies_in=0.20, swings_in=0.40)
DRIVES_IN_FOR = ARMS.sets_in    # seconds the bat goes on down with what it has hit


@dataclass
class Shaken:
    """What the blows taken so far are doing to the worker at one moment. All of it counts in blows:
    1 is what one blow of the usual strength does at its height. The vectors are level, in the scene."""
    arms: float = 0.0           # how far the guard is driven in
    crushed: float = 0.0        # how far the trunk is pressed down
    head: float = 0.0           # how far the head is knocked down
    head_aside: float = 0.0     # how far it is knocked to his right, away from a blow on his left (below 0: the other way)
    pressed_left: float = 0.0   # how far the trunk is pressed down on his left side (below 0: on his right)
    thrown: Vector = field(default_factory=Vector)      # the way the trunk is thrown, as long as the throw is hard
    slid: Vector = field(default_factory=Vector)        # how far he has been shifted along the floor
    feet: list[Vector] = field(default_factory=lambda: [Vector(), Vector()])    # the same for his left and right foot
    taken: float = 0.0          # how many blows he has taken, each counting as it sinks in


def shaken(blows: list[Landing], seconds: float, weakness: float) -> Shaken:
    """All the blows that have landed by that moment, added up. weakness is from 0 (unhurt) to 1."""
    slowed = 1.0 + SLOWER_WHEN_SPENT * weakness
    now = Shaken()
    for number, blow in enumerate(blows):
        since = seconds - blow.seconds
        if since <= 0.0:
            continue
        way = blow.velocity.normalized()
        trunk = blow.strength * TRUNK.at(since, slowed)
        now.arms += blow.strength * ARMS.at(since, slowed)
        now.crushed += trunk * max(0.0, -way.z)
        now.thrown += trunk * (Vector((way.x, way.y, 0.0)) + AWAY_FROM_ATTACKER * blow.away)
        now.head += blow.strength * head_down(since, slowed)
        now.head_aside += blow.strength * HEAD.at(since, slowed) * ON_HIS_LEFT[blow.on]
        now.pressed_left += trunk * ON_HIS_LEFT[blow.on]
        now.slid += blow.strength * knocked(since / SLIDES_FOR) * blow.away
        for foot in (0, 1):
            follows_after = FEET_FOLLOW_AFTER[(number + foot) % 2] * slowed
            now.feet[foot] += blow.strength * eased(share((since - follows_after) / FOOT_FOLLOWS_FOR)) * blow.away
        now.taken += eased(share(since / SINKS_IN_FOR))
    return now


def share(progress: float) -> float:
    return min(1.0, max(0.0, progress))


def knocked(progress: float) -> float:
    """From 0 to 1, fast at first and coming to rest: something a blow has driven or sent sliding."""
    return 1.0 - (1.0 - share(progress)) ** 2


def head_down(since: float, slowed: float) -> float:
    """The head is knocked down like the rest, but only part of it comes back with the swing: the
    rest stays down and comes up slowly."""
    stays = HEAD.driven(since) * exp(-max(0.0, since - HEAD.sets_in) / (HEAD_COMES_UP_IN * slowed))
    return (1.0 - HEAD_STAYS_DOWN) * HEAD.at(since, slowed) + HEAD_STAYS_DOWN * stays
