"""
One blow of the bat, from the stance and back into it, as a movement in time.

A blow is a recorded chop (the library's strike clips) over the stance, the
bat pointed as a swung bat points (blow_body.py). There are three kinds: a
quick chop from the shoulder, a full blow from over the head, and a heavy one
with the whole body, which the bat is first swung up for.

The chops were mimed, with an axe that weighed nothing and nothing to hit. So a
blow is played faster than it was recorded on its way down, the pace changing
gently around the top. And it ends where it lands: the bat stays on what it
hit, goes on down with a guard that gives way and springs back off it; the
body goes on for a moment, as far as the arms give, and comes to rest; then the
bat is hauled back up to the shoulder as he comes back into his stance. The
bottom of the mime's chop, and how he lifted his axe again, are not played.
"""

from dataclasses import dataclass
from typing import Callable

import numpy as np
from mathutils import Vector

from in_blender.acting import bat_lands
from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.blow_body import Body
from in_blender.acting.taking_blows import DRIVES_IN_FOR
from in_blender.motion.library import Clip
from in_blender.motion.pose import Pose, eased

FRAMES_A_SECOND = 24.0          # of the library's clips
PACE_EASES_OVER = 2.5           # frames of a clip either side of the top, over which the pace changes
GOES_ON_FOR = 4.0               # frames of a clip from the one in which the bat lands to the one the body comes to rest in
TIMED_EVERY = 0.05              # frames of a clip between two entries of a blow's timetable
SPRINGS_BACK_BY, SPRINGS_BACK_IN = 0.22, 0.11   # frames of the clip the bat rebounds by off what it hit, and the seconds that takes
RESTS_FOR = 0.17                # seconds from landing until the bat starts back up to the shoulder
BACK_IN_STANCE_AFTER = 0.1      # seconds after the bat is back over the shoulder by which he is in his stance again


@dataclass(frozen=True)
class Kind:
    """A kind of blow: which recorded chops it is made of and how they are played. Frames are of the
    clip, counted from its mark "raised"; paces are multiples of the recorded speed."""
    clips: tuple[str, ...]
    tipped: float               # degrees the recorded trunk is tipped further forward, to bow over someone on the floor
    enters: tuple[float, float]         # the frames between which he goes over into it from the stance
    winds_up: float             # the pace up to the top,
    swings: float               # and on the way down
    lifts_for: float            # seconds it takes to haul the bat back up to the shoulder


QUICK = Kind(("strike_quick_1", "strike_quick_2", "strike_quick_3", "strike_quick_4", "strike_quick_5", "strike_quick_6"),
             tipped=16.0, enters=(-7.0, 0.0), winds_up=1.15, swings=1.0, lifts_for=0.3)
FULL = Kind(("strike_1", "strike_2", "strike_3", "strike_4", "strike_5"),
            tipped=12.0, enters=(-6.5, 0.0), winds_up=1.1, swings=1.7, lifts_for=0.38)
HEAVY = Kind(("strike_heavy", "strike_heavy_2"),
             tipped=4.0, enters=(-10.0, -5.0), winds_up=1.3, swings=1.15, lifts_for=0.45)
KINDS = {"quick": QUICK, "full": FULL, "heavy": HEAVY}


class Timetable:
    """When each frame of a blow's clip is played, up to the one the body comes to rest in: faster
    on the way down than up to the top, the frame `touches` at the moment `lands`, and slowing to
    a stop from there."""

    def __init__(self, kind: Kind, clip: Clip, touches: float, lands: float):
        raised = clip.marks["raised"]
        self.frames = np.arange(raised + kind.enters[0] - 1.0, touches + GOES_ON_FOR, TIMED_EVERY)
        paces = np.array([pace_at(kind, raised, touches, frame) for frame in self.frames])
        seconds = np.cumsum(TIMED_EVERY / (FRAMES_A_SECOND * paces))
        self.seconds = seconds + lands - float(np.interp(touches, self.frames, seconds))
        self.frames_a_second = FRAMES_A_SECOND * kind.swings

    def frame_at(self, seconds: float) -> float:
        return float(np.interp(seconds, self.seconds, self.frames))

    def seconds_at(self, frame: float) -> float:
        return float(np.interp(frame, self.frames, self.seconds))


def pace_at(kind: Kind, raised: float, touches: float, frame: float) -> float:
    """The pace at a frame of a blow's clip: from one pace to the next gently about the top, and
    falling away from the frame in which the bat lands."""
    swinging = eased(share((frame - raised) / (2 * PACE_EASES_OVER) + 0.5))
    still_going = 1.0 - share((frame - touches) / GOES_ON_FOR) ** 0.5
    return max((kind.winds_up + (kind.swings - kind.winds_up) * swinging) * still_going, 1e-3)


class Swing:
    """One blow in time. `stopped_by` is what the bat lands on; `gives_way` says where that is at
    any moment after, for a guard that is driven in (None for what the bat simply rests on)."""

    def __init__(self, kind: Kind, body: Body, lands: float, stopped_by: list[Ball], from_metres: float,
                 gives_way: Callable[[float], list[Ball]] | None = None):
        self.kind, self.body, self.gives_way = kind, body, gives_way
        unstopped = bat_lands.as_recorded(body.clip, lands)
        self.blow = bat_lands.stopped(unstopped, body.hold.skeleton, body.at, stopped_by, from_metres)
        self.hit = self.blow.touches < body.clip.marks["lands"]
        self.times = Timetable(kind, body.clip, self.blow.touches, lands)
        self.starts, self.joined = (self.times.seconds_at(body.clip.marks["raised"] + frames) for frames in kind.enters)
        self.leaves, self.ends = lands + RESTS_FOR, lands + RESTS_FOR + kind.lifts_for + BACK_IN_STANCE_AFTER
        self.driven_to = None           # the frame of the clip the bat has got to once what it hit has given way

    @property
    def lands(self) -> float:
        return self.blow.lands

    def weight_at(self, seconds: float) -> float:
        """How much of him is in the blow at a moment, the rest being the stance: 0 to 1."""
        coming = eased(share((seconds - self.starts) / (self.joined - self.starts)))
        going = eased(share((seconds - self.leaves) / (self.ends - self.leaves)))
        return coming * (1.0 - going)

    def body_at(self, seconds: float) -> Pose:
        """His body at a moment of the blow. Its arms are still the chop's: the bat is put in his
        hands, where bat_at has it, by whoever asks."""
        return self.body.without_bat(self.times.frame_at(seconds))

    def bat_at(self, seconds: float) -> tuple[Vector, Vector]:
        """Where the bat is at a moment of the blow: the point midway between his fists, and the
        way it points. Swung by his hands until it lands; then on what it hit for a moment, and
        hauled back up to where the body has it cocked over the shoulder."""
        frame = self.times.frame_at(seconds)
        if seconds <= self.lands:
            return self.body.swung_bat_at(frame)
        stopped, points = self.body.swung_bat_at(self.bat_frame_at(seconds))
        cocked, back_over_shoulder = self.body.cocked_at(frame)
        hauled = eased(share((seconds - self.lands - RESTS_FOR) / self.kind.lifts_for))
        return stopped.lerp(cocked, hauled), points.slerp(back_over_shoulder, hauled)

    def bat_frame_at(self, seconds: float) -> float:
        """The frame of the clip whose bat he holds at a moment after it has landed: down with what
        gives way under it, then sprung back off it."""
        since = seconds - self.lands
        if since <= DRIVES_IN_FOR:
            return self.driven_in(seconds)
        if self.driven_to is None:
            self.driven_to = self.driven_in(self.lands + DRIVES_IN_FOR)
        rebound = SPRINGS_BACK_BY if self.hit else 0.0
        return self.driven_to - rebound * sprung(share((since - DRIVES_IN_FOR) / SPRINGS_BACK_IN))

    def driven_in(self, seconds: float) -> float:
        if self.gives_way is None:
            return self.blow.touches
        return bat_lands.comes_down_on(self.blow, self.body.hold.skeleton, self.body.at, self.gives_way(seconds))


def sprung(progress: float) -> float:
    """From 0 to 1, fast at first and coming to rest: a bat thrown back off what it hit."""
    return 1.0 - (1.0 - progress) ** 2


def share(progress: float) -> float:
    return min(1.0, max(0.0, progress))
