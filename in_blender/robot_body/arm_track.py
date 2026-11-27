"""
Where the arm's motors are told to be at each moment of a shot: a track of
moves, each taking the arm from wherever it then is to a new pose over a
stretch of time. Plain arithmetic, no Blender.

A move sets its own pace, and its joints need not start together. When the
shoulder goes first the elbow swings forward before the forearm unfolds, so the
hand travels in an arc as a real arm's does, not along a straight line.
"""

from typing import Callable, NamedTuple

from in_blender.robot_body.arm_pose import Pose

SPEEDING_UP = 0.32          # the share of a free move spent speeding up, and again slowing down


def gently(share: float) -> float:
    """A motor going freely from one pose to another: it speeds up, runs at its full speed and
    slows down, and its pull never changes at a stroke, so nothing starts or stops with a jerk."""
    if share > 0.5:
        return 1.0 - gently(1.0 - share)
    full_speed = 1.0 / (1.0 - SPEEDING_UP)
    if share >= SPEEDING_UP:
        return full_speed * (share - SPEEDING_UP / 2)
    part = share / SPEEDING_UP
    return full_speed * SPEEDING_UP * (part ** 3 - part ** 4 / 2)


def into_contact(share: float) -> float:
    """Sets off gently and arrives at full speed: a thrust that is stopped by what it hits."""
    return 2 * share ** 3 - share ** 4


def driven(share: float) -> float:
    """Sets off at full speed and comes to rest gently: an arm carried along by a force from outside."""
    return 1.0 - into_contact(1.0 - share)


# How much later than the first joint each joint starts, as a share of the move's time.
TOGETHER = Pose(yaw=0.0, shoulder=0.0, elbow=0.0, wrist=0.0, jaws=0.0)
SHOULDER_FIRST = Pose(yaw=0.0, shoulder=0.0, elbow=0.1, wrist=0.16, jaws=0.16)
ELBOW_FIRST = Pose(yaw=0.2, shoulder=0.25, elbow=0.0, wrist=0.0, jaws=0.0)


class Move(NamedTuple):
    start: float
    end: float
    to: Pose
    order: Pose = TOGETHER
    pace: Callable[[float], float] = gently


class Track:
    def __init__(self, first: Pose):
        self.first = first
        self.moves = []             # (move, the pose it sets out from), in the order they start

    def add(self, move: Move) -> None:
        """A move that starts while the one before is still going on takes over from it."""
        self.moves.append((move, self.at(move.start)))

    def stay(self, seconds: float) -> None:
        """From this moment the motors hold wherever they have got to."""
        self.add(Move(seconds, seconds, self.at(seconds)))

    def at(self, seconds: float) -> Pose:
        started = [entry for entry in self.moves if entry[0].start <= seconds]
        if not started:
            return self.first
        move, origin = started[-1]
        return part_way(move, origin, seconds)


def part_way(move: Move, origin: Pose, seconds: float) -> Pose:
    share = 1.0 if seconds >= move.end else (seconds - move.start) / (move.end - move.start)
    longest_wait = max(move.order)
    done = [move.pace(min(1.0, max(0.0, (share - wait) / (1.0 - longest_wait)))) for wait in move.order]
    return Pose(*(here + (there - here) * part for here, there, part in zip(origin, move.to, done)))
