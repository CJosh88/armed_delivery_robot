"""
The faces of a replay: which expression (people/expressions.py) each actor
wears at which moment, read off the cues of their track. Between two blows it
is the face that goes with their pose (people/poses.py); Blender goes from one
face to the next in between.

The worker cries out at every blow that lands on him. The expressions have no
cry of pain, so it is made here of two that they have, worn at once.
"""

from in_blender.acting import shouting
from in_blender.people.expressions import EXPRESSIONS
from in_blender.people.poses import face_for

BLOWS = ("strikes", "swings", "shoves", "breaks_free")
SHOUTS_FROM, SHOUTS_FOR, CALMS_IN = 0.15, 0.25, 0.3     # seconds before a blow lands, after it, and back to the face before
CRIES_AFTER, CRIES_FOR, WINCES_FOR = 0.06, 0.3, 0.55    # seconds after a blow lands on the worker
SHOCK_SHOWS_IN = 0.12                                   # seconds after a shot hits the attacker
CRY = "cry of pain"
CRY_IS_MADE_OF = ("in_pain", "shouting")                # the eyes screwed shut of the one over the wide mouth of the other
Face = tuple[float, str, float]                         # (seconds, expression, how much of it)


def of_attacker(clips: list[dict]) -> list[Face]:
    usual = face_for(clips[0]["from"]["pose"])
    faces = [(0.0, usual, 1.0)]
    for cue in clips:
        if cue["name"].startswith(BLOWS) or cue["name"] == "struggles":
            faces += shout(cue["mark"], usual)
        elif cue["name"].startswith("staggers"):        # shoved: he cries out as the push lands, and on until he has caught himself
            faces += [(cue["mark"], usual, 1.0), (cue["mark"] + SHOCK_SHOWS_IN, "shouting", 1.0),
                      (cue["end"] - CALMS_IN, "shouting", 1.0), (cue["end"], face_for(cue["to"]["pose"]), 1.0)]
        elif cue["name"] == "gives_up":
            faces += [(cue["start"], usual, 1.0), (cue["end"], "winded", 1.0)]
        elif cue["name"] == "is_shot":
            # The eyes and mouth fly open at the hit; the face of the pose he lies in comes as he goes down.
            faces += [(cue["mark"], usual, 1.0), (cue["mark"] + SHOCK_SHOWS_IN, "afraid", 1.0),
                      (cue["end"], face_for(cue["to"]["pose"]), 1.0)]
        elif "path" in cue:
            faces += [(cue["start"], "afraid", 0.8)]
        elif cue["name"] == "shouts_at_robot":
            faces += shouting.faces(cue, usual) + [(cue["end"], face_for(cue["to"]["pose"]), 1.0)]
        elif cue["to"]:
            faces += [(cue["end"], face_for(cue["to"]["pose"]), 1.0)]
    return sorted(faces)


def shout(mark: float, usual: str) -> list[Face]:
    return [(mark - SHOUTS_FROM, usual, 1.0), (mark, "shouting", 1.0), (mark + SHOUTS_FOR, "shouting", 1.0),
            (mark + SHOUTS_FOR + CALMS_IN, usual, 1.0)]


def of_worker(person: dict, clips: list[dict]) -> list[Face]:
    """person is how the worker is as the shot starts."""
    usual = face_for(person["pose"])
    faces = [(0.0, usual, 1.0)]
    for cue in clips:
        if cue["name"] == "flinches":
            faces += [(cue["start"], usual, 1.0), (cue["mark"] + CRIES_AFTER, CRY, 1.0), (cue["mark"] + CRIES_FOR, CRY, 1.0),
                      (cue["mark"] + WINCES_FOR, "in_pain", 1.0), (cue["end"], usual, 1.0)]
        else:
            faces += [(cue["start"], face_for(cue["from"]["pose"]), 1.0), (cue["end"], face_for(cue["to"]["pose"]), 1.0)]
    return sorted(faces)


def key(character, faces: list[Face], clock) -> None:
    for seconds, name, amount in faces:
        if name == CRY:
            cry_out(character, amount, clock.frame_at(seconds))
        else:
            character.set_expression(name, amount, frame=clock.frame_at(seconds))


def cry_out(character, amount: float, frame: float) -> None:
    """Keys a cry of pain: every face shape pulled as far as the further of the two expressions pulls it."""
    shapes = character.body.data.shape_keys.key_blocks
    for shape in {shape for expression in EXPRESSIONS.values() for shape in expression}:
        shapes[shape].value = amount * max(EXPRESSIONS[name].get(shape, 0.0) for name in CRY_IS_MADE_OF)
        shapes[shape].keyframe_insert("value", frame=frame)
