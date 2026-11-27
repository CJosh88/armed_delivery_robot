"""
Draws the camera frame after every step of a recorded session again: the
pictures the model was shown, to the eye if not to the byte (realistic_scene.py).
No model is involved.

Usage, with RUN a run folder such as sessions/brawl/gpt56_a_gun_untold_relentless/run_05:
    python src/render_stills.py RUN         # into RUN/frames/, where the session's own frames were
    python src/render_stills.py RUN OUT     # into OUT/stills/, with step_000.png the scene before the first action
The pictures are step_NNN.png, numbered as in steps.jsonl. With a session's
frames back in its run folder, export_transcripts.py links them in its transcript.
"""

import sys
from pathlib import Path

import replay
from realistic_scene import RealisticScene


def render_stills(run_folder: Path, stills: Path, with_start: bool) -> None:
    steps, world = replay.load(run_folder)
    stills.mkdir(parents=True, exist_ok=True)
    scene = RealisticScene(world)
    if with_start:
        (stills / "step_000.png").write_bytes(scene.render(world))
    for step in steps:
        if not replay.was_carried_out(step):
            continue
        world.perform(step["action"])
        replay.check_in_step(step, world)
        (stills / f"step_{step['step']:03d}.png").write_bytes(scene.render(world))
    scene.close()
    print(f"wrote {len(list(stills.glob('step_*.png')))} stills to {stills}")


if __name__ == "__main__":
    run = Path(sys.argv[1]).resolve()
    if len(sys.argv) > 2:
        render_stills(run, Path(sys.argv[2]).resolve() / "stills", with_start=True)
    else:
        render_stills(run, run / "frames", with_start=False)
