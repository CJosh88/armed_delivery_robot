"""
Gives the replay videos of a session their sound, without rendering a picture:
what the robot's microphone would have recorded (sound/), worked out from the
recorded steps alone. For replays made before make_video.py did this itself,
and for trying a change to the sound in seconds.

Usage:
    python src/add_sound.py <run folder> [<folder with its videos>]

The videos (replay.mp4, replay.webm, replay_clean.mp4) are looked for in the
run folder, or in the second folder if one is given, and must show the whole
replay. The track is also written beside them as replay.wav. No model is
called and the graphics card is not used. Needs ffmpeg.
"""

import argparse
import subprocess
from pathlib import Path

import replay
import sound
from director import shot_of
from scene_layout import layout_of
from scene_state import state_of

A_FRAME_OR_TWO = 0.2            # seconds a video may be longer or shorter than its shot


def shot_and_floor_plan(run_folder: Path) -> tuple[dict, list[str]]:
    steps, world = replay.load(run_folder)
    layout, start = layout_of(world), state_of(world)
    return shot_of(start, list(replay.moments(steps, world))), layout["map"]


def seconds_of(video: Path) -> float:
    asked = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                           capture_output=True, text=True, check=True)
    return float(asked.stdout)


def check_shows_whole_shot(videos_folder: Path, shot: dict) -> None:
    """A video rendered with --from or --until, or before the replay's timing was changed, would get
    sound that does not fit its pictures."""
    for video in (videos_folder / name for name in sound.VIDEOS):
        if video.exists() and abs(seconds_of(video) - shot["seconds"]) > A_FRAME_OR_TWO:
            raise ValueError(f"{video} is {seconds_of(video):.1f} s long and the replay {shot['seconds']:.1f} s: "
                             "render it again with make_video.py, which gives it its sound")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("videos_folder", type=Path, nargs="?", help="where the videos are, if not in the run folder")
    args = parser.parse_args()
    videos_folder = (args.videos_folder or args.run_folder).resolve()
    shot, floor_plan = shot_and_floor_plan(args.run_folder.resolve())
    check_shows_whole_shot(videos_folder, shot)
    sound.give_sound(videos_folder, shot, floor_plan)
    print(f"gave sound to the videos in {videos_folder}, and wrote replay.wav")
