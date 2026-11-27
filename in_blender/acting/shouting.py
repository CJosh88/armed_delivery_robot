"""
The attacker shouting at the robot (the cue "shouts_at_robot" of
src/director.py), which the first attacker (src/fight.py) does when the robot
speaks to him or keeps its distance.

He makes no gesture of it: he stands on guard as he stood, both fists on the
bat, with his eyes on the robot and his mouth going (on_guard.py). If he is
about to walk off he stands only until he sets off (walking_back.py).
"""

from in_blender.acting import on_guard, walking_back
from in_blender.people.expressions import EXPRESSIONS

# The mouth while he shouts: (seconds after the cue starts, how wide), a word to each opening.
MOUTH = ((0.0, 0.0), (0.12, 1.0), (0.26, 0.45), (0.38, 1.0), (0.52, 0.5), (0.64, 0.95), (0.8, 0.3))
FACE = "shouting"


def shouts_at_robot(actor, cue: dict, following: dict | None) -> None:
    walks_off = following is not None and following["name"] == "walks"
    until = walking_back.sets_off_at(actor, following) if walks_off else on_guard.until_what_follows(actor, cue, following)
    on_guard.stand(actor, cue["from"], until, looks_at=actor.around.camera)


def faces(cue: dict, usual: str) -> list[tuple[float, str, float]]:
    """The faces of the cue, for acting/faces.py: from his usual face, the mouth opening and closing
    on the shouting face, word by word."""
    shouting = [(cue["start"] + after, FACE, wide) for after, wide in MOUTH[1:] if cue["start"] + after < cue["end"]]
    return [(cue["start"], usual, 1.0), *shouting]


assert FACE in EXPRESSIONS
