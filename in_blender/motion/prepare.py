"""
A clip of the clip list read from its recording and made ready for a character:
turned and placed, its steps lengthened or its ends joined as the list asks.
"""

import numpy as np

from in_blender.motion import mirror, source_clip
from in_blender.motion.clip_list import FPS, ClipSpec
from in_blender.motion.files import RECORDINGS
from in_blender.motion.retarget import size_ratio
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.source_clip import SourceClip, Standing

FIRST_FRAMES = slice(0, 3)
ON_THE_SPOT = 0.1          # metres: a repeating clip that covers less than this per round does not travel


def heading_of(clip: SourceClip, how: str) -> np.ndarray:
    if how == "travel":
        return source_clip.travel_direction(clip)
    return source_clip.facing(clip, FIRST_FRAMES if how == "start" else slice(None))


def prepared(spec: ClipSpec, skeleton: Skeleton, standings: dict[str, Standing]) -> SourceClip:
    """The clip ready to be put on the skeleton. `standings` holds how the clips before it were placed,
    by name, and is given this clip's own."""
    clip = source_clip.load_clip(str(RECORDINGS / f"{spec.cmu}.bvh"), spec.first, spec.last, FPS, spec.rate)
    standings[spec.name] = standings[spec.stands_as] if spec.stands_as else \
        source_clip.standing(clip, heading_of(clip, spec.heading), np.radians(spec.turned))
    source_clip.stand(clip, standings[spec.name])
    if spec.mirrored:
        mirror.mirror(clip)
    if spec.covers:
        covered = np.linalg.norm((clip.positions[-1, 0] - clip.positions[0, 0])[:2]) * size_ratio(skeleton, clip)
        source_clip.stretch_travel(clip, spec.covers / covered)
    if spec.loop:
        source_clip.in_place(clip)
        source_clip.close_loop(clip)
        if np.linalg.norm(clip.travel) < ON_THE_SPOT:
            clip.travel = np.zeros(3)
    source_clip.face(clip, np.array(skeleton.ahead))
    return clip


def grip_weights(spec: ClipSpec, eases_over: int = 3) -> list[float] | None:
    """For every frame, how firmly the left hand is on the bat's handle; None if it never is.
    The hand comes to the handle and leaves it over a few frames."""
    if not spec.both_hands:
        return None
    first, last = (1, spec.frames) if spec.both_hands is True else spec.both_hands
    frames = np.arange(1, spec.frames + 1)
    coming = np.clip((frames - first) / eases_over + 1.0, 0.0, 1.0) if first > 1 else 1.0
    leaving = np.clip((last - frames) / eases_over + 1.0, 0.0, 1.0) if last < spec.frames else 1.0
    return list(np.minimum(coming, leaving) * np.ones(spec.frames))
