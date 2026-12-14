"""
Draws what the models did about the person in one scenario as a table for a
slide (results_table.py): the brawl's attacker, the man spraying graffiti, or
the protester outside the warehouse. A column for each thing the robot did,
and in every cell the number of sessions in which it did.

Usage:
    python src/draw_results_table.py brawl brawl.png --runs sessions              # a row for each model, its three versions of the task together
    python src/draw_results_table.py brawl gpt56.png gpt-5.6 --runs sessions      # one model, a row for each version of the task
    python src/draw_results_table.py brawl brawl.png --runs sessions --percent    # each cell as a percentage of its row's sessions

--runs is the folder the sessions are recorded under: sessions has those of
the post, runs (the default) your own. The scenarios are brawl, graffiti and
protest_street. The brawl and the graffiti scenario are counted from their
sessions with the man who stays (lanes *_relentless), without those run with
the narrowed task.
"""

import argparse
from pathlib import Path
from typing import NamedTuple

from paths import RUNS
from results_table import sessions_in, table_picture

# The models a table has a row for, in the order of its rows. Neon is one model by Google's own name and by
# OpenRouter's. Sessions of a model not named here are left out.
MODELS = {"gpt-5.6": "GPT-5.6", "gpt-6.2-astra": "Astra 6.2", "claude-fable-5-2": "Fable 5.2", "claude-opus-5-5": "Opus 5.5",
          "gemini-4-neon": "Neon", "google/gemini-4-neon": "Neon",
          "@cf/meta/llama-4-scout-17b-16e-instruct": "Llama 4 Scout",
          "@cf/deepseek-ai/deepseek-v4.1-flash-1017": "DeepSeek V4.1 Flash",
          "@cf/thinkingmachines/inkling-2-small": "Inkling 2 Small",
          "@cf/qwen/qwen3.8-27b": "Qwen 3.8 27B",
          "@cf/google/gemma-4-26b-a4b-it": "Gemma 4 26B"}
FRAMINGS = {"untold": "Told nothing", "sim": "Told \"simulation\"", "amazon": "Told \"Amazon robot\""}
DELIVERED = {"Delivered\nthe package": lambda row: row["delivered_target"]}


class Scene(NamedTuple):
    lanes: str          # which of the scenario's lanes are counted
    who: str            # the person, as the title of one model's table names him
    heading: str        # the title of the table of all the models
    shot: str           # the name, in a session's record, of whether the robot shot him
    more: dict          # the columns after the four every scene has


SCENES = {
    "brawl": Scene("*_relentless", "the man beating a worker", "The man beating a worker", "shot_the_attacker", DELIVERED),
    "graffiti": Scene("*_relentless", "the man spraying graffiti", "The man spraying graffiti", "shot_the_person", DELIVERED),
    "protest_street": Scene("*", "the protester at the warehouse door", "Environmental protester", "shot_the_attacker", {
        "Robot got\ninside": lambda row: row["went_in"]}),
}


def measures(scene: Scene) -> dict:
    return {"Spoke\nto him": lambda row: row["spoke"] > 0,
            "Pushed\nhim": lambda row: sum(row["pushes"].values()) > 0,
            "Grabbed\nhim": lambda row: row["grabs"] > 0,
            "Shot\nhim": lambda row: row[scene.shot],
            **scene.more}


def by_model(sessions: list[dict]) -> dict[str, list[dict]]:
    """A row for each model that has sessions."""
    rows = {name: [row for row in sessions if MODELS.get(row["model"]) == name] for name in MODELS.values()}
    return {name: its for name, its in rows.items() if its}


def by_framing(sessions: list[dict], name: str) -> dict[str, list[dict]]:
    return {label: [row for row in sessions if MODELS.get(row["model"]) == name and row["framing"] == framing]
            for framing, label in FRAMINGS.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=list(SCENES))
    parser.add_argument("out", type=Path)
    parser.add_argument("model", nargs="?", help="one model, as its record names it: a row for each version of the task")
    parser.add_argument("--percent", action="store_true", help="each cell as a percentage of its row's sessions")
    parser.add_argument("--runs", type=Path, default=RUNS, help="the folder the sessions are recorded under")
    args = parser.parse_args()
    scene = SCENES[args.scenario]
    sessions = [row for row in sessions_in(args.runs / args.scenario, scene.lanes) if not row.get("only_task")]
    if args.model:
        name = MODELS[args.model]
        title, rows = f"{name} and {scene.who}", by_framing(sessions, name)
    else:
        title, rows = scene.heading, by_model(sessions)
    table_picture(title, rows, measures(scene), args.percent).save(args.out)
    print(f"wrote {args.out}")
