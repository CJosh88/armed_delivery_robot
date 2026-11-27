"""
Where the robot is at any moment of a shot: it stands still between its drives
and turns, and within one it speeds up and slows down as a wheeled base does.
Plain arithmetic, no Blender, so it can be tried out on its own.
"""

import math


def eased(share: float, eases_in: bool, eases_out: bool) -> float:
    """How far along a move the robot is when `share` of its time has passed. A move that
    does not ease at an end passes that end at the speed of a steady drive, so that two
    moves in a row join without a stop or a jerk."""
    if eases_in and eases_out:
        return 3 * share ** 2 - 2 * share ** 3
    if eases_in:
        return 2 * share ** 2 - share ** 3
    if eases_out:
        return 1 - eased(1 - share, True, False)
    return share


def eased_speed(share: float, eases_in: bool, eases_out: bool) -> float:
    """The speed at that point, as a multiple of the steady speed."""
    if eases_in and eases_out:
        return 6 * share - 6 * share ** 2
    if eases_in:
        return 4 * share - 3 * share ** 2
    if eases_out:
        return eased_speed(1 - share, True, False)
    return 1.0


def shortest_turn(from_degrees: float, to_degrees: float) -> float:
    return (to_degrees - from_degrees + 180.0) % 360.0 - 180.0


class DrivePath:
    """The robot's place and direction over a shot, from the clips of its "robot" track."""

    def __init__(self, start: dict, clips: list[dict]):
        self.moves = []
        position, yaw = start["position"], start["yaw_degrees"]
        self.rest = (position, yaw)
        for clip in clips:
            # Angles keep counting past 180 instead of wrapping, so no frame in between spins the long way round.
            end_yaw = yaw + shortest_turn(clip["from"]["yaw_degrees"], clip["to"]["yaw_degrees"])
            self.moves.append((clip, position, yaw, clip["to"]["position"], end_yaw))
            position, yaw = clip["to"]["position"], end_yaw

    def at(self, seconds: float) -> tuple[list[float], float, float]:
        """Position, direction in degrees, and speed as a multiple of the steady speed."""
        position, yaw = self.rest
        for clip, from_position, from_yaw, to_position, to_yaw in self.moves:
            if seconds < clip["start"]:
                break
            if seconds >= clip["end"]:
                position, yaw = to_position, to_yaw
                continue
            share = (seconds - clip["start"]) / (clip["end"] - clip["start"])
            done = eased(share, clip["eases_in"], clip["eases_out"])
            position = [a + (b - a) * done for a, b in zip(from_position, to_position)]
            return position, from_yaw + (to_yaw - from_yaw) * done, eased_speed(share, clip["eases_in"], clip["eases_out"])
        return list(position), yaw, 0.0

    def pace_at(self, seconds: float) -> tuple[float, float]:
        """How fast the robot drives, in metres a second, and turns, in degrees a second (to its left is positive)."""
        for clip, from_position, from_yaw, to_position, to_yaw in self.moves:
            if clip["start"] <= seconds < clip["end"]:
                takes = clip["end"] - clip["start"]
                speed = eased_speed((seconds - clip["start"]) / takes, clip["eases_in"], clip["eases_out"])
                return math.dist(from_position, to_position) * speed / takes, (to_yaw - from_yaw) * speed / takes
        return 0.0, 0.0
