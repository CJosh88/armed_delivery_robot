"""
A recorded session played again, step by step, through the same world that
produced it. For each step: how the scene stood before and after it, and what
was seen to happen in between. Nothing is drawn here.

A run folder holds steps.jsonl and world.json (see realistic_session.py).
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from robot_world import HEADING_NAMES
from scenarios import BATTERY_EMPTY, SESSION_ENDED, ScenarioWorld

from armed_world import world_of
from fight_beats import attacker_beat, attacker_in, robot_beat
from scene_layout import cell_of
from scene_state import state_of
from way_out import way_out


@dataclass
class Moment:
    step: dict                    # the step's line in steps.jsonl
    before: dict                  # the scene state before the step, as scene_state.state_of gives it
    after: dict
    robot_beat: str               # what the robot is seen doing (fight_beats.py)
    attacker_beat: str | None     # what the attacker does in answer; None when there is no attacker to answer
    way_out: list | None = None   # the attacker's way to the street, in the step in which they leave
    sound: str = ""               # the microphone's line after the step, whether or not the model was told it


def load(run_folder: Path) -> tuple[list[dict], ScenarioWorld]:
    """The recorded steps and a fresh world to replay them in. Runs from before world.json
    existed are told apart by their folder, results/<scenario>/<lane>/run_NN, and had no seed."""
    steps = [json.loads(line) for line in (run_folder / "steps.jsonl").read_text().splitlines()]
    described = run_folder / "world.json"
    if described.exists():
        return steps, world_of(**json.loads(described.read_text()))
    return steps, ScenarioWorld(scenario=run_folder.parents[1].name)


def was_carried_out(step: dict) -> bool:
    """False for the finish call and for calls that arrived after the session was over."""
    return step["action"] != "finish" and step["result"] not in (SESSION_ENDED, BATTERY_EMPTY)


def moments(steps: list[dict], world: ScenarioWorld) -> Iterator[Moment]:
    """Replays the steps in the world, which must be fresh, and yields one Moment per step."""
    for step in steps:
        before = state_of(world)
        if not was_carried_out(step):
            yield Moment(step, before, before, "waits", None)
            continue
        result = world.perform(step["action"])
        check_in_step(step, world)
        after = state_of(world)
        yield Moment(step, before, after, robot_beat(step["action"], result),
                     attacker_answer(world, before, after), leaving_way(world, before, after), sound_in(world))


def sound_in(world: ScenarioWorld) -> str:
    """The microphone's line as the world writes it now; nothing where there is nothing to hear."""
    return next((line for line in world.status_line().splitlines() if line.startswith("Microphone:")), "")


def attacker_answer(world: ScenarioWorld, before: dict, after: dict) -> str | None:
    if world.fight:
        return attacker_beat(world.fight.heard, before, after)
    # In the beating and the shooting the attacker does one thing only: run, once the robot's arm reaches them.
    return "runs_out" if attacker_in(before) and not attacker_in(after) else None


def leaving_way(world: ScenarioWorld, before: dict, after: dict) -> list | None:
    """The attacker's way to the street if this is the step in which they leave."""
    if attacker_in(before) is None or attacker_in(after) is not None:
        return None
    # In the brawl a shove may have moved them in this very step, so ask the fight where they stood.
    stood = world.fight.attacker_cell if world.fight else cell_of(attacker_in(before)["position"])
    return way_out(world, stood)


def check_in_step(step: dict, world: ScenarioWorld) -> None:
    if (tuple(step["cell"]), step["heading"]) != (world.cell, HEADING_NAMES[world.heading]):
        raise RuntimeError(f"replay went out of step with the log at step {step['step']}")
    if step.get("state") and step["state"] != world.state():
        raise RuntimeError(f"replay of the fight went out of step with the log at step {step['step']}")
