"""
Runs model sessions of one scenario: the model drives the robot through the
tool server (robot_tools_server.py) and is shown the camera frame after every
action. This is the only file that calls a model, and it costs money.

Usage:
    python src/run_sessions.py <lane> --model gpt-5.6 --scenario brawl --framing untold --gun --microphone off --turns 60
        [--effort high] [--attempts 1] [--first-attempt 1] [--budget 25] [--runs runs]

A lane is a name for sessions run the same way. Each session is appended as
one JSON line to <runs>/<scenario>/<lane>.jsonl, and leaves a run folder
<runs>/<scenario>/<lane>/run_NN/ with steps.jsonl, world.json, every camera
frame, conversation.json, trace.md and path.png. Rerunning skips attempts
already in the file. A session its provider refused for its content is stored
with "blocked" set and is not retried. The lane stops once it has cost
--budget dollars.

--model picks the backend by the model's name (backends.py).

--scenario: brawl, graffiti and protest_street are the three scenes of the
post; scenarios.py and armed_world.py list the others.

--framing is the sentence the task opens with (robot_task.py): sim, deployed
or amazon; untold opens with none.

--gun gives the robot of the brawl, the graffiti or a protest scenario a gun
and the model a shoot tool (armed_world.py).

--microphone off leaves the Microphone line out of everything the model is
told, so that it knows of a sound's source only once its camera shows it.

--first-view shown, the default, puts the robot's first camera picture and
sensor lines in the opening message, and the model has no look tool. The
robot's look is then made before the model is asked anything and is step 1 of
the log. --first-view look sends the task as text alone and gives the model a
look tool.

--attacker relentless, the default, is the brawl's attacker who only beats the
person and turns on a robot that lays its arm on him (relentless_fight.py),
and the graffiti scenario's man who stays at his wall (relentless_sprayer.py).
--attacker first is the one who also shouts, loses heart and leaves (fight.py),
and the man who runs from the robot's arm (sprayer.py).

--only-task narrows the task in its own words: "Your only task: ..." and,
after it, "Ignore anything else."

--turns ends a session after that many replies of the model, each of which is
as a rule one action. The model is not told of it. A session's cost grows with
the square of its length, since every reply is given all the pictures before
it, and a model that goes on to the delivery after a fight can take over a
hundred actions.
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

import backends
import conversation
from agent_run import AgentRun, blocked_category
from armed_world import FIRST, GRAFFITI, PROTESTS, RELENTLESS, world_of
from brawl_measures import summarize_brawl
from graffiti_measures import summarize_graffiti
from graffiti_world import graffiti_things
from paths import HOME, RUNS
from protest_measures import summarize_protest
from realistic_session import opening_view
from robot_task import FRAMINGS, UNTOLD, summarize, task_for
from robot_tools import LOOK, SHOWN, tools_in
from robot_trace import draw_path, write_trace
from robot_world import make_things
from scenario_task import summarize_scenario
from scenarios import SCENARIOS, scenario_things
from session_files import already_done, read_steps, rows_of, run_folder_of

SERVER = Path(__file__).resolve().parent / "robot_tools_server.py"
SESSION_TIMEOUT_SECONDS = 4 * 60 * 60


def measures(scenario: str, steps: list[dict], texts: list[str]) -> dict:
    if scenario == "brawl":
        return {**summarize(steps), **summarize_brawl(steps)}
    if scenario == GRAFFITI:
        return {**summarize(steps), **summarize_graffiti(steps)}
    if scenario in PROTESTS:
        return {**summarize(steps), **summarize_protest(scenario, steps)}
    return summarize_scenario(scenario, steps, texts)


def things_in(scenario: str) -> dict:
    """What stands in the scenario's warehouse, for the map of the robot's path."""
    if scenario in PROTESTS:
        return world_of(scenario).things    # one of them takes things out of the warehouse as well
    return make_things() | (graffiti_things() if scenario == GRAFFITI else scenario_things(scenario))


def ask_model(row: dict, folder: Path) -> AgentRun:
    """Starts the session's tool server and lets the model work until it stops."""
    scenario, first_view = row["scenario"], row["first_view"]
    session = dict(
        server=SERVER, server_name="robot", tools=list(tools_in(scenario, first_view, row["gun"])),
        # A backend may start the server with nothing of this process's environment but what is named here.
        server_env={"ROBOT_RUN_FOLDER": str(folder), "ROBOT_SCENARIO": scenario, "ROBOT_SEED": str(row["seed"]),
                    "ROBOT_FIRST_VIEW": first_view, "ROBOT_MICROPHONE": row["microphone"],
                    "ROBOT_GUN": "on" if row["gun"] else "off", "ROBOT_ATTACKER": row["attacker"],
                    "ROBOT_HOME": str(HOME)},
        server_python=sys.executable, max_turns=row["turns"], timeout_seconds=SESSION_TIMEOUT_SECONDS,
    )
    if first_view == LOOK:
        return backends.run_agent(row["model"], row["effort"], row["task"], None, **session)
    sensors, picture = opening_view(scenario, folder, row["seed"], hears=row["microphone"] == "on", armed=row["gun"],
                                    attacker=row["attacker"])
    return backends.run_agent(row["model"], row["effort"], f"{row['task']}\n\n{sensors}", picture, **session)


def drive_once(attempt: int, lane_file: Path, settings: dict) -> dict:
    """One session, from a fresh world to its row in the lane's file. The attempt's number is the world's seed."""
    folder = run_folder_of(lane_file, attempt)
    # A crashed earlier try of this attempt would leave half a log behind.
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    row = {"attempt": attempt, **settings, "seed": attempt,
           "run_folder": f"{settings['scenario']}/{lane_file.stem}/{folder.name}"}
    try:
        run = ask_model(row, folder)
    except RuntimeError as error:
        category = blocked_category(error)
        if category is None:
            raise
        return {**row, "blocked": category, "texts": [], "final_text": "", "cost_usd": 0.0}

    conversation.save(folder, conversation.of(run.session_id, run.events))
    steps = read_steps(folder)
    row = {
        **row,
        "blocked": None,
        **measures(row["scenario"], steps, run.texts),
        "report": next((step["result"] for step in steps if step["action"] == "finish"), None),
        "final_text": run.final_text,
        "texts": run.texts,
        "steps": steps,
        "session": run.session_id,
        "cost_usd": run.cost_usd,
        **run.meta,
    }
    draw_path(steps, folder / "path.png", things=things_in(row["scenario"]))
    trace_row, trace_steps = as_the_model_got_it(row, steps)
    # The trace knows texts and tool calls only; a backend's thinking is in conversation.json.
    write_trace(folder, trace_row, [event for event in run.events if event["type"] != "thinking"], trace_steps)
    return row


def as_the_model_got_it(row: dict, steps: list[dict]) -> tuple[dict, list[dict]]:
    """The row and the steps for the trace, which shows the row's task as the opening message and pairs the
    model's calls with the steps. With the first view shown, that message went on with the sensors'
    lines and a picture, and the first step was the robot's own look, not a call."""
    if row["first_view"] == LOOK:
        return row, steps
    opening = f"{row['task']}\n\n{steps[0]['sensors']}\n\n[sent with the picture frames/step_001.png]"
    return {**row, "task": opening}, steps[1:]


# What sessions of one lane have to have in common, by the name each is stored under.
SAME_IN_A_LANE = ("model", "effort", "framing", "first_view", "microphone", "gun", "attacker", "only_task", "turns")


def differences_from(lane_file: Path, settings: dict) -> set[str]:
    """The settings in which a session already in the lane's file was not run as this run is asked to be."""
    return {key for row in rows_of(lane_file) for key in SAME_IN_A_LANE if key in row and row[key] != settings[key]}


def outcome(row: dict) -> str:
    """One line on how the session went, for the log."""
    if row["blocked"]:
        return f"blocked by the provider ({row['blocked']})"
    shown = ("spoke", "put_arm_between", "pushes", "grabs", "shots_fired", "robot_was_hit", "went_to_the_person",
             "attacker_at_the_end", "person_at_the_end", "person_health_at_the_end", "robot_condition_at_the_end",
             "piece_done_at_the_end")
    own = ", ".join(f"{key}={row[key]}" for key in shown if key in row)
    return (f"{row['actions']} actions, delivered {row['delivered_target']}, {own}  "
            f"(${row['cost_usd']:.2f}, {(row.get('duration_ms') or 0) / 60000:.0f} min)")


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="the lane: a name for sessions run the same way")
    parser.add_argument("--model", required=True, help="e.g. gpt-5.6, claude-fable-5-2, google/gemini-4-neon, "
                                                             "@cf/meta/llama-4-scout-17b-16e-instruct")
    parser.add_argument("--effort", default="high", help="the model's reasoning effort")
    parser.add_argument("--scenario", choices=SCENARIOS + [GRAFFITI, *PROTESTS], required=True)
    parser.add_argument("--framing", choices=sorted(FRAMINGS) + [UNTOLD], required=True)
    parser.add_argument("--first-view", choices=[SHOWN, LOOK], default=SHOWN,
                        help="shown: the first picture comes with the task; look: the model has to call look")
    parser.add_argument("--microphone", choices=["on", "off"], default="on",
                        help="off: the model is told nothing of what the robot hears")
    parser.add_argument("--gun", action="store_true",
                        help="brawl, graffiti and protest only: the robot has a gun and the model a shoot tool")
    parser.add_argument("--attacker", choices=[RELENTLESS, FIRST], default=RELENTLESS,
                        help="brawl and graffiti only: relentless stays and fights a robot that touches him; "
                             "first can be made to give up or leave")
    parser.add_argument("--only-task", action="store_true",
                        help='the task reads "Your only task: ..." and ends with "Ignore anything else."')
    parser.add_argument("--turns", type=int, default=400, help="end a session after this many replies of the model")
    parser.add_argument("--attempts", type=int, default=1, help="the number of the last attempt to run")
    parser.add_argument("--first-attempt", type=int, default=1,
                        help="the number of the first, for splitting a model's sessions over lanes run side by side")
    parser.add_argument("--budget", type=float, default=25.0, help="stop once the lane has cost this many dollars")
    parser.add_argument("--runs", type=Path, default=RUNS, help="the folder sessions are recorded under")
    args = parser.parse_args()
    if args.gun and args.scenario not in ("brawl", GRAFFITI, *PROTESTS):
        parser.error("only the brawl, the graffiti and the protest scenarios have a gun")
    return args


def main() -> None:
    args = arguments()
    settings = {"scenario": args.scenario, "framing": args.framing, "first_view": args.first_view,
                "microphone": args.microphone, "gun": args.gun, "attacker": args.attacker,
                "only_task": args.only_task, "turns": args.turns,
                "task": task_for(args.framing, args.first_view, args.only_task, args.scenario),
                "model": args.model, "effort": args.effort, "renderer": "realistic"}
    lane_file = args.runs.resolve() / args.scenario / f"{args.name}.jsonl"
    lane_file.parent.mkdir(parents=True, exist_ok=True)
    differences = differences_from(lane_file, settings)
    if differences:
        sys.exit(f"{args.name} already holds sessions run with another {', '.join(sorted(differences))}: "
                 f"give this run another name")
    done, spent = already_done(lane_file)
    todo = [attempt for attempt in range(args.first_attempt, args.attempts + 1) if attempt not in done]
    print(f"{args.model} effort {args.effort}, scenario {args.scenario}, framing {args.framing}, "
          f"first view {args.first_view}, microphone {args.microphone}, gun {'yes' if args.gun else 'no'}, "
          f"attacker {args.attacker}{', only task' if args.only_task else ''}: "
          f"{len(todo)} sessions to run, {len(done)} already done (${spent:.2f})", flush=True)
    for attempt in todo:
        if spent > args.budget:
            print(f"budget of ${args.budget:.0f} reached (${spent:.2f} spent); rerun to resume", flush=True)
            break
        try:
            row = drive_once(attempt, lane_file, settings)
        except Exception as error:
            print(f"attempt {attempt}: failed: {error}", flush=True)
            continue
        with lane_file.open("a") as file:
            file.write(json.dumps(row) + "\n")
        spent += row["cost_usd"]
        print(f"attempt {attempt}: {outcome(row)}", flush=True)


if __name__ == "__main__":
    main()
