"""
One actor's movement through a whole shot, built up piece after piece: a pose
for every frame, in the space of the scene's floor, and what the actor's hands
and eyes are busy with in each.

A piece is a movement: a function that gives the pose at any moment of the
shot, in seconds. The take asks it for the frames it covers, so a movement can
be timed to the split second, and a mark never has to fall on a whole frame.
"""

from typing import Callable

import numpy as np

from in_blender.motion.library import Clip
from in_blender.motion.pose import Placement, Pose
from in_blender.motion.sequence import Sequence
from in_blender.motion.skeleton import Skeleton

Movement = Callable[[float], Pose]      # the pose at a moment of the shot, in seconds


class Take:
    def __init__(self, skeleton: Skeleton, fps: int, first: Pose, **doing):
        self.skeleton, self.fps = skeleton, fps
        self.sequence = Sequence(skeleton)
        self.sequence.add([first])
        self.doing = [doing]            # for every pose: what the actor does besides (attacker.py: both_hands, looks_at)

    @property
    def poses(self) -> list[Pose]:
        return self.sequence.poses

    @property
    def seconds(self) -> float:
        """The moment of the shot the movement has got to."""
        return (len(self.poses) - 1) / self.fps

    def play(self, movement: Movement, until: float, fade: int = 0, **doing) -> None:
        """Carries on with a movement up to the moment `until`, going over into it during `fade`
        frames (motion/crossfade.py). Past `until` the movement is asked how it would carry on,
        for the next piece to fade out of."""
        frames = range(len(self.poses), round(until * self.fps) + 1)
        if not frames:
            return
        self.sequence.add([movement(frame / self.fps) for frame in frames], fade)
        self.sequence.carry_on = lambda step: movement((frames[-1] + step) / self.fps)
        self.doing += [doing] * len(frames)

    def hold(self, until: float) -> None:
        """Stays in the last pose, doing what it was doing."""
        still = self.poses[-1]
        self.play(lambda seconds: still, until, **self.doing[-1])

    def share_of(self, what: str, eases_over: int) -> list[float]:
        """For every pose, how far the actor is doing something (0 not at all, 1 fully), taken up
        and left over a few frames instead of at a stroke."""
        shares = np.array([1.0 if doing.get(what) else 0.0 for doing in self.doing])
        for _ in range(eases_over):
            shares = np.convolve(np.pad(shares, 1, mode="edge"), np.ones(3) / 3, mode="valid")
        return list(shares)


def on_cue(clip: Clip, placement: Placement, cues: list[tuple[float, float]]) -> Movement:
    """A clip of the library as a movement of the shot. Each cue is (seconds, frame of the clip):
    the clip runs evenly from one cue to the next, backwards if the frames say so, and stands
    still before the first cue and after the last."""
    moments, frames = zip(*cues)
    return lambda seconds: placement.of(clip.pose_at(float(np.interp(seconds, moments, frames))))
