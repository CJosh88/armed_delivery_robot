"""
What the worker does of his own accord between two blows, once he has got over
the last one: he pulls his guard tight, or steals a glance up at the attacker,
or turns a shoulder to him, a different thing after each blow. (He also draws
his feet after him, one at a time: taking_blows.py.) And when no blow has come
for a while, he looks up now and then to see why.
"""

from dataclasses import dataclass
from math import pi, sin

from mathutils import Vector

from in_blender.acting.landing import Landing

TIGHTENS, GLANCES, TURNS = "tightens", "glances", "turns"
AFTER_EACH_BLOW = (TIGHTENS, TURNS, GLANCES)    # what he does after the first blow, the second, the third, and round again
STARTS_AFTER, LASTS = 0.42, 0.5                 # seconds after a blow, and for how long
OVER_BEFORE_NEXT = 0.25         # seconds before the next blow lands by which he has stopped: he sees it coming
TOO_SHORT = 0.2                 # seconds: with less time than this he does nothing
SLOWER_WHEN_SPENT = 0.8         # how much later and longer, as a share, for someone with no health left
QUIET_AFTER, LOOKS_EVERY, LOOKS_FOR = 2.2, 3.7, 0.9     # seconds without a blow before he looks up, between looks, and for each
FACE_ABOVE_FIST = 0.45          # metres from the attacker's fist as a blow lands up to his face


@dataclass
class Doing:
    """How far he is into each thing he can do, from 0 to 1, and the point he glances at."""
    tightens: float = 0.0
    turns: float = 0.0
    glances: float = 0.0
    at: Vector | None = None


def doing(blows: list[Landing], scares: list[float], seconds: float, weakness: float) -> Doing:
    """What he is doing at that moment. scares are the moments blows came down at him, landed or not."""
    now = Doing()
    slowed = 1.0 + SLOWER_WHEN_SPENT * weakness
    for number, blow in enumerate(blows):
        starts = blow.seconds + STARTS_AFTER * slowed
        next_comes = min((scare for scare in scares if scare > blow.seconds), default=float("inf"))
        lasts = min(LASTS * slowed, next_comes - OVER_BEFORE_NEXT - starts)
        amount = swell(seconds - starts, lasts) if lasts > TOO_SHORT else 0.0
        does = AFTER_EACH_BLOW[number % len(AFTER_EACH_BLOW)]
        setattr(now, does, max(getattr(now, does), amount))
        if does == GLANCES and amount > 0.0:
            now.at = face_of_attacker(blow)
    quiet_for = seconds - max(scares, default=seconds)
    if blows and quiet_for > QUIET_AFTER:
        now.glances = swell((quiet_for - QUIET_AFTER) % LOOKS_EVERY, LOOKS_FOR)
        now.at = face_of_attacker(blows[-1])
    return now


def face_of_attacker(blow: Landing) -> Vector:
    """Where the worker looks for the face of the one who struck that blow."""
    return blow.fist + Vector((0.0, 0.0, FACE_ABOVE_FIST))


def swell(since: float, lasts: float) -> float:
    """From 0 up to 1 and down again, over `lasts` seconds from the moment it starts."""
    return sin(pi * since / lasts) ** 2 if 0.0 < since < lasts else 0.0
