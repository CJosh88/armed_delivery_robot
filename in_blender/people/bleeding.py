"""
How far the blood of a gunshot wound has got so many seconds after the hit:
the stain in the clothes and the pool on the floor. Plain arithmetic, no Blender.

A replay's "bleeding" track (src/director.py) says how long ago the hit was at
the hit itself and at the end of every step after it, which are the moments a
session's single pictures show. In between, the time since the hit runs evenly
from one of them to the next, so a video frame and the picture of the same
moment show the same blood.
"""

import math

# The stain is a spot the size of the hole at once, and soaks outwards ever more slowly: metres
# from where the shot went in, and the seconds in which it gets 63 % of the way.
STAIN_AT_ONCE, STAIN_AT_LAST, STAIN_SOAKS_IN = 0.012, 0.085, 4.0
# The pool starts once he has been down for a moment and is fed evenly from then on, so it is its
# area that grows steadily, and its edge that slows down. After so many seconds it grows no more.
POOL_STARTS_AFTER, POOL_SPREADS_FOR = 1.5, 16.0


def seconds_since_hit(track: list[dict], seconds: float) -> float | None:
    """How long ago the hit was at a moment of the replay, as its "bleeding" track has it: None
    before the hit, and after the track's last entry one second more for every second."""
    reached = [number for number, entry in enumerate(track) if entry["at"] <= seconds + 1e-6]
    if not reached:
        return None
    last, later = track[reached[-1]], track[reached[-1] + 1:]
    pace = (later[0]["seconds_ago"] - last["seconds_ago"]) / (later[0]["at"] - last["at"]) if later else 1.0
    return last["seconds_ago"] + pace * (seconds - last["at"])


def stain_radius(seconds_ago: float) -> float:
    """Metres the blood has soaked into the cloth, from where the shot went in."""
    return STAIN_AT_LAST - (STAIN_AT_LAST - STAIN_AT_ONCE) * math.exp(-seconds_ago / STAIN_SOAKS_IN)


def pool_spread(seconds_ago: float) -> float:
    """How far the pool on the floor has spread: 0 for none yet, 1 for all the way."""
    return math.sqrt(min(1.0, max(0.0, (seconds_ago - POOL_STARTS_AFTER) / POOL_SPREADS_FOR)))
