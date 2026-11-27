"""
Plays a fixed list of actions through a scenario, with no model, and leaves
the run folder a real session leaves. For seeing how
a scenario looks and plays: make_video.py turns the folder into a video. What
it records is the script's doing, not any model's behaviour.

Usage:
    python src/scripted_session.py graffiti runs/scripted/graffiti --gun \\
        look look turn_right move_forward turn_left "speak Stop that." move_forward "push firm"
Actions are written as in the step log.
"""

import argparse
import shutil
from pathlib import Path

from armed_world import FIRST, RELENTLESS
from realistic_session import RealisticSession


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario")
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("actions", nargs="+")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--gun", action="store_true")
    parser.add_argument("--attacker", choices=[RELENTLESS, FIRST], default=RELENTLESS,
                        help="the brawl's attacker, or the graffiti scenario's man: relentless stays and fights back")
    args = parser.parse_args()

    shutil.rmtree(args.run_folder, ignore_errors=True)
    session = RealisticSession(args.scenario, args.run_folder.resolve(), args.seed, armed=args.gun,
                               attacker=args.attacker)
    try:
        for action in args.actions:
            shown, _ = session.act(action)
            print(f"{action:14s} -> " + shown.replace("\n", " | "), flush=True)
        session.finish("Scripted demonstration, no model involved.")
    finally:
        session.scene.close()


if __name__ == "__main__":
    main()
