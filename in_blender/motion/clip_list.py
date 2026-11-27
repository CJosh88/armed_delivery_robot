"""
The clip list, clips.json: every movement of the library, where in the CMU
recordings it comes from, how it is made ready, and the moments inside it that
acting needs to know.

A clip is frames `first` to `last` of the recording `cmu` (the file's own
numbering, frame 0 an added T-pose), baked at 24 frames a second onto each
character named in `roles`. Its options:

    rate         frames a second the recording was captured at, where that is not 120. Every
                 file says 120, but CMU's own pages list subjects 62, 75, 77, 79 and 80 at 60:
                 read as 120, their movements run at twice the speed they were made at
    heading      how the clip is turned to head along +X, the way a character faces:
                 "facing" (the default): the hips face that way on average over the clip;
                 "start": they do in the first frames (turns); "travel": the clip moves that way (walking)
    turned       degrees the clip is turned further to the left after that: for a blow that would
                 otherwise land beside the place straight ahead, for a held arm to point there
    stands_as    the name of an earlier clip of the same recording: this one is turned and
                 placed exactly as that one, so that the two share their footing and each
                 starts where it stood in the recording
    loop         the last frame is made equal to the first, the steady travel is taken out and
                 kept as the Action's "travel": metres covered per round
    covers       metres the clip is made to cover, by lengthening or shortening every step
    touching     the body lies or sits on the floor: every frame is put on the floor by the mesh
    both_hands   [first, last] frames of the baked clip in which the left hand holds the bat's
                 handle too (true: all of it)
    mirrored     the recording is played as its mirror image, left and right changed over, once
                 it has been turned by `heading` and `turned`: for a movement recorded on the
                 other hand than the character needs it on (mirror.py)
    bat_points   in a clip with both_hands: the way the bat's handle points in every frame, as
                 [ahead, to the left, up] of the chest, where the recorded hands held something
                 else and say nothing of a bat (bat_hold.py)
    fists_moved  with bat_points: how far the fists are moved from where the recorded hands were,
                 in metres [ahead, to the left, up] of the chest

`marks` are moments, in frames of the baked clip (the first frame is 1): for a blow
"raised" (the bat up, ready) and "lands" (its far end at its lowest); for a swing
"contact"; for a fall "hits_floor"; others as the clip's `what` says. A clip with a
blow in it heads so that the blow lands straight ahead, along +X. How far a clip
turns and where it ends are not written here: they are measured on each character
when the clip is baked (library.Clip.turns, ends_at).
"""

import json
from dataclasses import dataclass, field

from in_blender.motion.files import CLIP_LIST

FPS = 24
HEADINGS = ("facing", "start", "travel")


@dataclass(frozen=True)
class ClipSpec:
    name: str
    roles: tuple[str, ...]
    cmu: str
    first: int
    last: int
    what: str
    rate: int = 120
    heading: str = "facing"
    turned: float = 0.0
    stands_as: str = ""
    loop: bool = False
    covers: float = 0.0
    touching: bool = False
    both_hands: tuple[int, int] | bool = False
    mirrored: bool = False
    bat_points: list[float] | None = None
    fists_moved: list[float] | None = None
    marks: dict[str, int] = field(default_factory=dict)

    @property
    def frames(self) -> int:
        """How many frames the baked clip has."""
        return round((self.last - self.first) / self.rate * FPS) + 1


def read() -> list[ClipSpec]:
    clips = []
    for row in json.loads(CLIP_LIST.read_text())["clips"]:
        row["roles"] = tuple(row["roles"])
        if isinstance(row.get("both_hands"), list):
            row["both_hands"] = tuple(row["both_hands"])
        clips.append(ClipSpec(**row))
    check(clips)
    return clips


def footing_of(clip: ClipSpec, clips: list[ClipSpec]) -> str:
    """The name clips share when they stand on the same spots of one recording's floor; "" for a clip that shares with none."""
    shared = {other.stands_as for other in clips if other.stands_as}
    return clip.stands_as or (clip.name if clip.name in shared else "")


def check(clips: list[ClipSpec]) -> None:
    """Raises on what a slip of the hand in clips.json would otherwise turn into a wrong movement."""
    earlier: dict[str, ClipSpec] = {}
    for clip in clips:
        if clip.name in earlier:
            raise ValueError(f"clips.json names {clip.name} twice")
        if clip.heading not in HEADINGS:
            raise ValueError(f"{clip.name}: heading is {clip.heading!r}, not one of {HEADINGS}")
        stands_as = earlier.get(clip.stands_as)
        if clip.stands_as and (stands_as is None or stands_as.cmu != clip.cmu or stands_as.stands_as):
            raise ValueError(f"{clip.name}: stands_as must name an earlier clip of the same recording that stands by itself")
        outside = [name for name, frame in clip.marks.items() if not 1 <= frame <= clip.frames]
        if outside:
            raise ValueError(f"{clip.name}: marks {outside} are outside its {clip.frames} frames")
        earlier[clip.name] = clip
