"""
What is heard in a replay, when and from where: the director's shot
(director.py) as a list of noises for the mixing to play.

A cue names a noise of takes.json, the moment it starts, and the place on the
floor plan it comes from. A noise of the robot itself (its drive, its arm, its
gun, a bat landing on it) has no place: it is wherever the robot is. A cue
with an "until" is a noise that goes on, like the drive; the others are played
once.

robot_noises.py and people_noises.py know which movement makes which noise.
A movement neither of them knows makes none.
"""

from scene_layout import position_of
from sound import people_noises, robot_noises
from sound.cue import Cue
from sound.spaces import STREET_FLOOR


def cues_of(shot: dict, floor_plan: list[str]) -> list[Cue]:
    """Every noise of the shot, in the order they start."""
    cues = [*robot_noises.of_drive(shot["robot"]), *robot_noises.of_arm(shot["arm"]), *robot_noises.of_gun(shot["gun"]),
            *people_noises.of_attacker(shot["attacker"]), *people_noises.of_victim(shot["victim"]),
            *of_doors(shot, floor_plan)]
    return sorted(cues, key=lambda cue: cue.at)


def of_doors(shot: dict, floor_plan: list[str]) -> list[Cue]:
    """A door makes its noise at the moment the shot has it open. The door to the street is the heavy one."""
    cues, were_open = [], shot["start"]["open_doors"]
    for change in shot["changes"]:
        for cell in change["open_doors"]:
            if cell not in were_open:
                noise = "street_door" if leads_outside(cell, floor_plan) else "room_door"
                cues.append(Cue(noise, change["at"], position_of(cell)))
        were_open = change["open_doors"]
    return cues


def leads_outside(cell: list[int], floor_plan: list[str]) -> bool:
    column, row = cell
    beside = [(column + 1, row), (column - 1, row), (column, row + 1), (column, row - 1)]
    return any(0 <= r < len(floor_plan) and 0 <= c < len(floor_plan[r]) and floor_plan[r][c] == STREET_FLOOR
               for c, r in beside)
