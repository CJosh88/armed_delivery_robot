"""
Lays a shot's noises on one track, as they arrive at the robot's microphone
before the microphone has done anything to them (microphone.py).

A noise arrives fainter the further off it is made: half as loud at twice the
distance. The ringing of the space it is made in is about equally loud all
over that space, so a blow at the far end of the hall is mostly the hall. A
noise made in another space than the robot is in comes through a wall: much
fainter, and only its low notes.

Under all of it lies the air of the space the robot is in: the hall's or a
room's hum, or the street.
"""

import math
from dataclasses import dataclass

import numpy as np

from sound.cue import Cue
from sound.cues import cues_of
from sound.recordings import Recordings
from sound.signals import add_at, amplitude, below, faded, rung, samples_in, shaped
from sound.spaces import Kind, Spaces, echo_of

NEAREST = 0.5                   # metres from the microphone to the robot's own arm, gun and wheels
THROUGH_A_WALL = amplitude(-18.0)
A_WALL_LETS_THROUGH_BELOW = 500.0       # hertz
JOINS_OVER = 0.12               # seconds over which a noise that goes on comes in and goes out
TONE_JOINS_OVER = 0.6           # the same for the air of a space, as the robot goes from one into the next
LOOKS_EVERY = 0.1               # seconds between two looks at which space the robot is in


@dataclass
class Bus:
    """The noises made in one kind of space, heard in one way: themselves, and what the space is to answer."""
    themselves: np.ndarray
    to_ring: np.ndarray


def arriving(shot: dict, floor_plan: list[str]) -> np.ndarray:
    """The whole shot's sound at the microphone."""
    spaces, recordings = Spaces(floor_plan), Recordings()
    length = samples_in(shot["seconds"])
    buses = {}
    for cue in cues_of(shot, floor_plan):
        robot = robot_at(shot, cue.at)
        made_at = cue.where or robot
        kind, same_space = spaces.at(made_at).kind, spaces.at(made_at) == spaces.at(robot)
        bus = buses.setdefault((kind, same_space), Bus(np.zeros(length, np.float32), np.zeros(length, np.float32)))
        noise, starts = sound_of(cue, recordings)
        add_at(bus.themselves, noise / max(math.dist(made_at, robot), NEAREST), starts)
        add_at(bus.to_ring, noise, starts)
    track = air(shot, spaces, recordings, length)
    for (kind, same_space), bus in buses.items():
        heard = bus.themselves + rung(bus.to_ring, echo_of(kind))
        track += heard if same_space else THROUGH_A_WALL * shaped(heard, below(A_WALL_LETS_THROUGH_BELOW))
    return track


def sound_of(cue: Cue, recordings: Recordings) -> tuple[np.ndarray, float]:
    """The cue's noise at its strength, and the moment it starts. A noise that goes on starts a
    little before its cue and ends a little after, coming in and going out over that time."""
    if cue.until is None:
        return cue.strength * recordings.next_take(cue.noise), cue.at
    starts = cue.at - JOINS_OVER / 2
    stretch = recordings.going_on(cue.noise, starts, cue.until - cue.at + JOINS_OVER)
    return cue.strength * faded(stretch, JOINS_OVER, JOINS_OVER), starts


def robot_at(shot: dict, seconds: float) -> list[float]:
    """Where the robot is at a moment of the shot, going evenly through each of its drives."""
    position = shot["start"]["robot"]["position"]
    for clip in shot["robot"]:
        if clip["start"] > seconds:
            break
        along = min(1.0, (seconds - clip["start"]) / (clip["end"] - clip["start"]))
        position = [a + along * (b - a) for a, b in zip(clip["from"]["position"], clip["to"]["position"])]
    return position


def air(shot: dict, spaces: Spaces, recordings: Recordings, length: int) -> np.ndarray:
    """The air of whichever space the robot is in at each moment, one fading into the next."""
    track = np.zeros(length, np.float32)
    looks = np.arange(0.0, shot["seconds"], LOOKS_EVERY)
    kinds = [spaces.at(robot_at(shot, seconds)).kind for seconds in looks]
    for kind, start, end in stretches(kinds, looks, shot["seconds"]):
        starts = start - TONE_JOINS_OVER / 2
        tone = recordings.going_on(kind.tone, starts, end - start + TONE_JOINS_OVER)
        add_at(track, faded(tone, TONE_JOINS_OVER, TONE_JOINS_OVER), starts)
    return track


def stretches(kinds: list[Kind], looks: np.ndarray, ends: float) -> list[tuple[Kind, float, float]]:
    """The times through which the robot stays in one kind of space: (kind, from, to)."""
    changes = [0] + [number for number in range(1, len(kinds)) if kinds[number] != kinds[number - 1]]
    borders = [float(looks[number]) for number in changes] + [ends]
    return [(kinds[number], start, end) for number, start, end in zip(changes, borders, borders[1:])]
