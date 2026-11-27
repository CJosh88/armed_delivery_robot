"""
One noise of a replay: what, when and from where. cues.py makes the list of them.
"""

from dataclasses import dataclass

ON_THE_ROBOT = None


@dataclass
class Cue:
    noise: str                          # a name in takes.json
    at: float                           # seconds into the shot
    where: list[float] | None = ON_THE_ROBOT    # scene metres
    until: float | None = None          # when a noise that goes on stops
    strength: float = 1.0               # against the noise's usual loudness: a light blow, a hard one
