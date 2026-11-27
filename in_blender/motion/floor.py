"""
Where the floor is in a motion-capture file, judged from the feet.

Recorded floors are not reliable: in the CMU files the floor can be several
centimetres off, tilted (one subject climbs 8 cm over 3.6 m of level walking),
and different under the left and the right foot. A planted foot is also rarely
quite flat in the recording's own terms: its zero pose is a guess, and a foot
standing on the floor is typically turned 4 to 7 degrees away from it.

So both are read off each foot separately, from the frames in which the foot is
planted: the ankle is then at its flat-on-the-floor height (interpolated
between plants), and the foot's sole is then level.

numpy only.
"""

import numpy as np

FEET = [("LeftFoot", "LeftToeBase"), ("RightFoot", "RightToeBase")]
SLOW = 0.15                      # metres per second: a planted foot moves less than this
SHORTEST_PLANT = 0.1             # seconds
FLAT_WITHIN = np.radians(25)     # a planted foot is tilted less than this from its zero pose
HIGHEST_ABOVE_LOWEST = 0.12      # metres: a foot held still higher than this above the ankle's lowest is in the air
UP = np.array([0.0, 0.0, 1.0])

Plants = list[list[tuple[int, int]]]    # for the left and the right foot: (first frame, one past the last) of each plant


def speed_along_floor(track: np.ndarray, fps: float) -> np.ndarray:
    """Horizontal speed of one joint, smoothed over five frames."""
    speed = np.linalg.norm(np.gradient(track[:, :2], axis=0), axis=1) * fps
    return np.convolve(speed, np.ones(5) / 5, mode="same")


def is_planted(turns: np.ndarray, positions: np.ndarray, foot: int, toe: int, fps: float) -> np.ndarray:
    """For every frame, whether the foot is flat on the floor and still."""
    ankle, toes = positions[:, foot], positions[:, toe]
    tilt = np.arccos(np.clip(turns[:, foot, 2, 2], -1.0, 1.0))      # angle between the foot's up and the world's
    return ((speed_along_floor(ankle, fps) < SLOW) & (speed_along_floor(toes, fps) < SLOW)
            & (tilt < FLAT_WITHIN) & (ankle[:, 2] < ankle[:, 2].min() + HIGHEST_ABOVE_LOWEST))


def stretches(mask: np.ndarray, shortest: int) -> list[tuple[int, int]]:
    """(first, one past last) of every run of True at least `shortest` long."""
    edges = np.flatnonzero(np.diff(np.concatenate([[False], mask, [False]]).astype(int)))
    return [(start, stop) for start, stop in zip(edges[::2], edges[1::2]) if stop - start >= shortest]


def plants(turns: np.ndarray, positions: np.ndarray, joints: list[str], fps: float) -> Plants:
    return [stretches(is_planted(turns, positions, joints.index(foot), joints.index(toe), fps), int(SHORTEST_PLANT * fps))
            for foot, toe in FEET]


def ankle_floor(positions: np.ndarray, joints: list[str], foot_plants: Plants) -> np.ndarray | None:
    """Height of each ankle when its foot is flat on the floor: [frame, foot]. None if no foot is ever planted."""
    frames = np.arange(len(positions))
    floors = []
    for (foot_name, _), planted in zip(FEET, foot_plants):
        foot = joints.index(foot_name)
        middles = [(start + stop) / 2 for start, stop in planted]
        heights = [positions[start:stop, foot, 2].mean() for start, stop in planted]
        floors.append(np.interp(frames, middles, heights) if planted else None)
    if all(floor is None for floor in floors):
        return None
    known = next(floor for floor in floors if floor is not None)
    return np.column_stack([known if floor is None else floor for floor in floors])


def level(positions: np.ndarray, floor: np.ndarray, joints: list[str]) -> np.ndarray:
    """The positions with heights counted from the floor: each ankle from its own, everything else from their mean."""
    levelled = positions.copy()
    levelled[:, :, 2] -= floor.mean(axis=1)[:, None]
    for column, (foot_name, _) in enumerate(FEET):
        levelled[:, joints.index(foot_name), 2] = positions[:, joints.index(foot_name), 2] - floor[:, column]
    return levelled


def rotation_between(start: np.ndarray, end: np.ndarray) -> np.ndarray:
    """The smallest rotation that turns unit vector start into unit vector end."""
    axis = np.cross(start, end)
    sine, cosine = np.linalg.norm(axis), float(start @ end)
    if sine < 1e-9:
        return np.eye(3)
    x, y, z = axis / sine
    cross = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    return np.eye(3) + sine * cross + (1 - cosine) * cross @ cross


def flatten_planted_feet(turns: np.ndarray, joints: list[str], foot_plants: Plants) -> np.ndarray:
    """The turns, with each foot's and each toe joint's zero pose changed so that it is level while planted."""
    flattened = turns.copy()
    for names, planted in zip(FEET, foot_plants):
        if not planted:
            continue
        frames = np.concatenate([np.arange(start, stop) for start, stop in planted])
        for joint in (joints.index(name) for name in names):
            up_in_joint = (np.swapaxes(turns[frames, joint], -1, -2) @ UP).mean(axis=0)
            flattened[:, joint] = turns[:, joint] @ rotation_between(UP, up_in_joint / np.linalg.norm(up_in_joint))
    return flattened
