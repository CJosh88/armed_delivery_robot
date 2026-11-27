"""
A stretch of a motion-capture file made ready for a character: resampled to the
frame rate of the replay, every joint's rotation expressed as "how far it has
turned since the file's zero pose", heights counted from the floor, and the
whole thing moved to start over the origin and head along +X, the way a
character faces in its own frame (x ahead, y to its left, z up). A foot the
recording lost sight of is carried by its shin.

numpy only.
"""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from in_blender.motion import floor
from in_blender.motion.bvh import read_bvh, turns_and_positions

ZERO_POSE = 0                   # the CMU files begin with one added frame in which the body stands in a T
LOWER_LEGS = [("LeftLeg", "LeftFoot", "LeftToeBase"), ("RightLeg", "RightFoot", "RightToeBase")]    # shin, foot, toes
# A foot turned this far against its shin is not on an ankle: in the recordings that are sound the furthest is 65 degrees.
ANKLE_NEVER_GOES = np.radians(110.0)
LOST_A_LITTLE_LONGER = 6        # frames of the recording before and after, in which the foot is on its way over
FOUND_AGAIN_OVER = 12           # further frames over which the recording's own foot is taken up again
LEVEL = np.array([1.0, 1.0, 0.0])


@dataclass
class SourceClip:
    joints: list[str]
    turns: np.ndarray                  # [frame, joint, 3, 3] how far each joint has turned since the zero pose
    positions: np.ndarray              # [frame, joint, xyz] metres
    heights_from_floor: bool           # True: height 0 is an ankle whose foot is flat on the floor. False: unknown
    zero_pose_positions: np.ndarray    # [joint, xyz] where the joints are in the zero pose, which faces +X
    travel: np.ndarray                 # what in_place() took out: the ground covered over the clip's length

    def joint(self, name: str) -> int:
        return self.joints.index(name)

    def __len__(self) -> int:
        return len(self.turns)


@dataclass
class Standing:
    """How a clip is put in its standard place: moved so that `start` is the origin, then turned about the vertical."""
    start: np.ndarray
    turn: np.ndarray


@lru_cache(maxsize=4)
def levelled_file(path: str, rate: float) -> tuple[list[str], np.ndarray, np.ndarray, bool]:
    """A whole file with its floor found: joint names, turns, positions, and whether a floor was
    found at all (it is not when no foot ever stands). rate is the frames a second it was
    captured at, which is not always what the file says (clip_list.py)."""
    motion = read_bvh(path)
    turns, positions = turns_and_positions(motion)
    names = motion.names()
    turns = with_lost_feet_carried(turns @ np.swapaxes(turns[ZERO_POSE], -1, -2), names)
    foot_plants = floor.plants(turns, positions, names, rate)
    ankle_floor = floor.ankle_floor(positions, names, foot_plants)
    if ankle_floor is None:
        return names, turns, positions, False
    return (names, floor.flatten_planted_feet(turns, names, foot_plants),
            floor.level(positions, ankle_floor, names), True)


def with_lost_feet_carried(turns: np.ndarray, joints: list[str]) -> np.ndarray:
    """The turns, with every foot the recording lost sight of carried by its shin instead. Someone
    sitting down on the floor hides the markers on the feet, and a foot is then reported turned
    right round against its shin: both feet of 75_20, for as long as its subject sits. A foot
    turned further than any ankle goes is turned as its shin is, which leaves the ankle as it is
    in the zero pose; the toes keep their own bend. The recording's foot is taken up again over a
    few frames either side."""
    mended = turns.copy()
    frames = np.arange(len(turns))
    for shin, foot, toes in ([joints.index(name) for name in leg] for leg in LOWER_LEGS):
        lost = np.flatnonzero(angle_of(turns[:, foot] @ np.swapaxes(turns[:, shin], -1, -2)) > ANKLE_NEVER_GOES)
        if len(lost) == 0:
            continue
        frames_away = np.abs(frames[:, None] - lost).min(axis=1)
        carried = np.clip(1.0 - (frames_away - LOST_A_LITTLE_LONGER) / FOUND_AGAIN_OVER, 0.0, 1.0)[:, None, None]
        mended[:, foot] = proper_rotations((1 - carried) * turns[:, foot] + carried * turns[:, shin])
        mended[:, toes] = mended[:, foot] @ np.swapaxes(turns[:, foot], -1, -2) @ turns[:, toes]
    return mended


def angle_of(turns: np.ndarray) -> np.ndarray:
    """How far each rotation turns, in radians."""
    return np.arccos(np.clip((np.trace(turns, axis1=-2, axis2=-1) - 1.0) / 2.0, -1.0, 1.0))


def load_clip(path: str, first: int, last: int, fps: float, rate: float) -> SourceClip:
    """Frames first..last of the file, in its own numbering, captured at rate a second, resampled to fps."""
    names, turns, positions, floor_found = levelled_file(path, rate)
    wanted = first + np.arange(int(round((last - first) / rate * fps)) + 1) * rate / fps
    wanted = np.minimum(wanted, len(positions) - 1)
    before = np.floor(wanted).astype(int)
    after = np.minimum(before + 1, len(positions) - 1)
    weight = (wanted - before)[:, None, None]
    return SourceClip(joints=names,
                      turns=proper_rotations(turns[before] * (1 - weight[..., None]) + turns[after] * weight[..., None]),
                      positions=positions[before] * (1 - weight) + positions[after] * weight,
                      heights_from_floor=floor_found,
                      zero_pose_positions=positions[ZERO_POSE],
                      travel=np.zeros(3))


def proper_rotations(matrices: np.ndarray) -> np.ndarray:
    """The rotation nearest to each matrix. A blend of two rotations is not quite a rotation itself."""
    left, _, right = np.linalg.svd(matrices)
    return left @ right


def facing(clip: SourceClip, frames: slice = slice(None)) -> np.ndarray:
    """Horizontal unit vector: the way the hips face, averaged over the clip or over some of its frames."""
    across = (clip.positions[frames, clip.joint("LeftUpLeg")] - clip.positions[frames, clip.joint("RightUpLeg")]).mean(axis=0)
    forward = np.array([across[1], -across[0], 0.0])
    return forward / np.linalg.norm(forward)


def travel_direction(clip: SourceClip) -> np.ndarray:
    """Horizontal unit vector from where the hips start to where they end."""
    moved = (clip.positions[-1, 0] - clip.positions[0, 0]) * LEVEL
    return moved / np.linalg.norm(moved)


def standing(clip: SourceClip, heading: np.ndarray, turned: float = 0.0) -> Standing:
    """The standing that puts the first frame's hips over the origin and turns heading to +X, and
    then so many radians further to the left."""
    return Standing(start=clip.positions[0, 0] * LEVEL,
                    turn=turn_about_vertical(turned - np.arctan2(heading[1], heading[0])))


def turn_about_vertical(angle: float) -> np.ndarray:
    cos, sin = np.cos(angle), np.sin(angle)
    return np.array([[cos, -sin, 0.0], [sin, cos, 0.0], [0.0, 0.0, 1.0]])


def stand(clip: SourceClip, where: Standing) -> None:
    clip.positions = (clip.positions - where.start) @ where.turn.T
    clip.turns = where.turn @ clip.turns


def face(clip: SourceClip, ahead: np.ndarray) -> None:
    """Turns the whole recording, zero pose included, about the vertical, for a character whose
    own frame has its ahead along `ahead` instead of +X."""
    turn = turn_about_vertical(np.arctan2(ahead[1], ahead[0]))
    clip.positions = clip.positions @ turn.T
    clip.zero_pose_positions = clip.zero_pose_positions @ turn.T
    clip.turns = turn @ clip.turns @ turn.T
    clip.travel = clip.travel @ turn.T


def stretch_travel(clip: SourceClip, factor: float) -> None:
    """Make the clip cover `factor` times the ground it covers, by lengthening or shortening every step.
    Only where the hips and ankles are changes; a planted foot stays planted."""
    direction = travel_direction(clip)
    along = (clip.positions - clip.positions[0, 0]) @ direction
    clip.positions = clip.positions + (factor - 1.0) * along[..., None] * direction


def in_place(clip: SourceClip) -> None:
    """Take out the steady horizontal travel, so that the clip ends over the spot where it starts.
    What was taken out is kept in clip.travel, for moving the character along at that speed."""
    clip.travel = (clip.positions[-1, 0] - clip.positions[0, 0]) * LEVEL
    progress = np.linspace(0.0, 1.0, len(clip))[:, None, None]
    clip.positions = clip.positions - progress * clip.travel


def close_loop(clip: SourceClip) -> None:
    """Bend the clip a little so that its last frame equals its first and it can repeat.
    The mismatch between the two is spread evenly over the whole clip."""
    progress = np.linspace(0.0, 1.0, len(clip))[:, None, None]
    clip.positions = clip.positions + progress * (clip.positions[0] - clip.positions[-1])
    correction = clip.turns[0] @ np.swapaxes(clip.turns[-1], -1, -2)        # turns the last frame into the first
    eye = np.eye(3)
    partly = proper_rotations(eye + progress[..., None] * (correction - eye))  # fine for the few degrees involved
    clip.turns = partly @ clip.turns
