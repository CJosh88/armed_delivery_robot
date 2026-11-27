"""
The spaces a noise can be made and heard in: the hall, the three rooms and the
street outside, and how each of them rings.

They are told apart on the floor plan (scene_layout.py: "map"): two cells are
in one space if there is a way from one to the other that crosses no wall. A
doorway is a wall cell, so an open door joins nothing.

A space's ringing is not a recording. It is made here: the first echoes off
the walls, the floor and the roof, each after the time sound needs there and
back, and behind them noise that dies away as slowly as a space of that size
with those surfaces lets it. How long that is, and how loud the ringing is
against the noise itself, are Sabine's and the critical-distance formulas'
answers for the hall's 11 x 4 x 3.6 metres of brick, concrete and sheet steel,
and for a 3 x 3 x 2.7 metre room with a tiled ceiling. The street's are a guess.
"""

from dataclasses import dataclass
from functools import cache

import numpy as np

from sound.signals import RATE, below, faded, samples_in, shaped

METRES_A_SECOND = 343.0
WALL, STREET_FLOOR = "#", "o"
A_HALL_HAS_CELLS = 12           # floor cells from which a space is the hall and not a room
THROWN_BACK = 0.8               # how much of a noise a hard wall throws back
HIGH_NOTES_FROM, HIGH_NOTES_DIE_IN = 2000.0, 0.6     # hertz; the high notes die in this much of the time


@dataclass(frozen=True)
class Kind:
    name: str
    tone: str                   # the recording of its air (takes.json)
    dies_in: float              # seconds in which its ringing falls by 60 decibels
    rings: float                # how loud the ringing sets in, against the noise itself heard at one metre
    echoes_from: tuple[float, ...]   # metres to the surfaces that throw the first echoes back


HALL = Kind("hall", "hall_tone", dies_in=1.3, rings=1.6, echoes_from=(1.2, 2.0, 2.4, 5.5))
ROOM = Kind("room", "room_tone", dies_in=0.3, rings=2.0, echoes_from=(1.2, 1.5, 1.5))
STREET = Kind("street", "street_tone", dies_in=0.5, rings=0.25, echoes_from=(1.2, 2.0, 6.0))


@dataclass(frozen=True)
class Space:
    number: int
    kind: Kind


class Spaces:
    """The spaces of one floor plan."""

    def __init__(self, floor_plan: list[str]):
        self.space_of = {}      # for every floor cell (column, row), the space it is in
        floor = {(column, row) for row, line in enumerate(floor_plan) for column, sign in enumerate(line) if sign != WALL}
        number = 0
        while floor:
            cells = flooded(floor, min(floor))
            outside = any(floor_plan[row][column] == STREET_FLOOR for column, row in cells)
            kind = STREET if outside else HALL if len(cells) >= A_HALL_HAS_CELLS else ROOM
            self.space_of.update({cell: Space(number, kind) for cell in cells})
            floor -= cells
            number += 1

    def at(self, position: list[float]) -> Space:
        """The space of a place in scene metres. A place in a doorway is in the space whose floor is nearest."""
        column, row = position[0], -position[1]
        nearest = min(self.space_of, key=lambda cell: (cell[0] - column) ** 2 + (cell[1] - row) ** 2)
        return self.space_of[nearest]


def flooded(floor: set[tuple[int, int]], start: tuple[int, int]) -> set[tuple[int, int]]:
    """Every floor cell that can be reached from the start without crossing a wall."""
    reached, edge = {start}, [start]
    while edge:
        column, row = edge.pop()
        for cell in ((column + 1, row), (column - 1, row), (column, row + 1), (column, row - 1)):
            if cell in floor and cell not in reached:
                reached.add(cell)
                edge.append(cell)
    return reached


@cache
def echo_of(kind: Kind) -> np.ndarray:
    """What comes back from a space of this kind after one sharp bang of height 1 heard at a metre."""
    length = samples_in(kind.dies_in * 1.3)
    echo = np.zeros(length, dtype=np.float32)
    for metres in kind.echoes_from:
        there_and_back = 2.0 * metres
        echo[samples_in(there_and_back / METRES_A_SECOND)] += THROWN_BACK / there_and_back
    return echo + kind.rings * ringing(kind, length)


def ringing(kind: Kind, length: int) -> np.ndarray:
    """Noise dying away as the space's ringing does, the high notes sooner. Its whole energy is 1."""
    seconds = np.arange(length) / RATE
    noise = np.random.default_rng(seed=length).standard_normal(length).astype(np.float32)
    low = shaped(noise, below(HIGH_NOTES_FROM))
    high = noise - low
    dying = low * 10.0 ** (-3.0 * seconds / kind.dies_in) + high * 10.0 ** (-3.0 * seconds / (kind.dies_in * HIGH_NOTES_DIE_IN))
    # The ringing sets in with the first echoes, not before them.
    sets_in = min(kind.echoes_from) * 2.0 / METRES_A_SECOND
    dying = faded(dying * (seconds >= sets_in), sets_in + 0.02, 0.05)
    return (dying / np.sqrt(np.sum(dying ** 2))).astype(np.float32)
