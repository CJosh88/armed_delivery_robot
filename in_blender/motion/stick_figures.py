"""
Stick-figure pictures of motion-capture files, for choosing a clip and its
frames before anything is baked. Left limbs are blue, right limbs red, spine
and head black; the grey line is the floor.

This is the one file of the folder that runs outside Blender (it needs Pillow,
which Blender's Python does not have):

    python -B in_blender/motion/stick_figures.py sheet 80_71 out.png [--first F] [--last F] [--panels 16]
    python -B in_blender/motion/stick_figures.py overview out.png 76_11 90_18:60:394 ... [--panels 12]

"sheet" shows one clip in detail, every panel one frame, seen from the figure's
right side (top row) and from the front (row below). "overview" shows many
clips, one row of side views each. A clip is the name of a file among the
fetched assets (assets/motion.json) or a path to a .bvh file. Frame numbers are
the file's own: 120 a second in the CMU files, frame 0 being an added T-pose.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from in_blender.home import ASSETS  # noqa: E402
from in_blender.motion.bvh import Motion, read_bvh, turns_and_positions  # noqa: E402

CLIPS = ASSETS / "cmu_motion_capture"
COLOURS = {"left": (40, 90, 220), "right": (215, 50, 40), "middle": (20, 20, 20)}
METRES_SHOWN = 2.3                       # each panel is this many metres wide
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SHEET_WIDTH = 1024
WHITE, GREY, PALE, BLACK = (255, 255, 255), (170, 170, 170), (225, 225, 225), (0, 0, 0)


def side_of(joint: str) -> str:
    if joint.startswith(("Left", "LHip", "LThumb")):
        return "left"
    return "right" if joint.startswith(("Right", "RHip", "RThumb")) else "middle"


def views(joints: np.ndarray, names: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Level unit vectors drawn to the right in the two views of one frame: the way the hips face
    (seen from the figure's right side), and from its right hip to its left (seen from the front)."""
    across = joints[names.index("LeftUpLeg")] - joints[names.index("RightUpLeg")]
    across = np.array([across[0], across[1], 0.0]) / max(np.hypot(across[0], across[1]), 1e-6)
    return np.array([across[1], -across[0], 0.0]), across


def draw_figure(draw: ImageDraw.ImageDraw, motion: Motion, joints: np.ndarray, corner: tuple[int, int],
                size: tuple[int, int], to_the_right: np.ndarray, floor: float) -> None:
    """One stick figure in a panel, centred on its hips."""
    width, height = size
    scale = width / METRES_SHOWN
    floor_line = corner[1] + height - 10
    draw.line([corner[0] + 4, floor_line, corner[0] + width - 4, floor_line], fill=GREY, width=1)

    def pixel(point: np.ndarray) -> tuple[float, float]:
        return (corner[0] + width / 2 + float((point - joints[0]) @ to_the_right) * scale,
                floor_line - (point[2] - floor) * scale)

    for number, joint in enumerate(motion.joints):
        if joint.parent >= 0:
            draw.line([pixel(joints[joint.parent]), pixel(joints[number])], fill=COLOURS[side_of(joint.name)], width=2)
    head = pixel(joints[motion.names().index("Head")])
    draw.ellipse([head[0] - 3, head[1] - 3, head[0] + 3, head[1] + 3], fill=COLOURS["middle"])
    draw.rectangle([corner[0], corner[1], corner[0] + width - 1, corner[1] + height - 1], outline=PALE)


def load(clip: str, first: int, last: int | None) -> tuple[Motion, np.ndarray, int, int, float]:
    """A file, its joint positions, the frame range kept within the file, and the floor's height in that range."""
    motion = read_bvh(clip if clip.endswith(".bvh") else str(CLIPS / f"{clip}.bvh"))
    positions = turns_and_positions(motion)[1]
    last = len(positions) - 1 if last is None else min(last, len(positions) - 1)
    first = max(1, first)
    floor = float(np.percentile(positions[first:last + 1, :, 2].min(axis=1), 5))
    return motion, positions, first, last, floor


def sheet(clip: str, out: str, panels: int, first: int, last: int | None) -> None:
    motion, positions, first, last, floor = load(clip, first, last)
    frames = np.linspace(first, last, panels).round().astype(int)
    columns = min(panels, 8)
    size = (SHEET_WIDTH // columns, 150)
    header = 22
    picture = Image.new("RGB", (SHEET_WIDTH, header + -(-panels // columns) * 2 * size[1]), WHITE)
    draw = ImageDraw.Draw(picture)
    font = ImageFont.truetype(FONT, 11)
    draw.text((4, 4), f"{Path(clip).stem}  frames {first}-{last} of {len(positions) - 1} "
                      f"({(last - first) * motion.frame_time:.1f} s at {motion.fps:.0f} a second)  "
                      f"top: from its right side, below: from the front", fill=BLACK, font=font)
    for number, frame in enumerate(frames):
        column, row = number % columns, number // columns
        for view, to_the_right in enumerate(views(positions[frame], motion.names())):
            corner = (column * size[0], header + (row * 2 + view) * size[1])
            draw_figure(draw, motion, positions[frame], corner, size, to_the_right, floor)
        draw.text((column * size[0] + 3, header + row * 2 * size[1] + 2), f"f{frame}", fill=(90, 90, 90), font=font)
    picture.save(out)


def overview(out: str, clips: list[str], panels: int) -> None:
    """One row per clip: its name, then side views spread evenly over the clip (or over clip:first:last)."""
    label_width = 92
    size = ((SHEET_WIDTH - label_width) // panels, 112)
    picture = Image.new("RGB", (SHEET_WIDTH, len(clips) * size[1]), WHITE)
    draw = ImageDraw.Draw(picture)
    font = ImageFont.truetype(FONT, 11)
    for row, named in enumerate(clips):
        clip, _, frame_range = named.partition(":")
        first, _, last = frame_range.partition(":")
        motion, positions, first, last, floor = load(clip, int(first or 1), int(last) if last else None)
        top = row * size[1]
        draw.text((3, top + 4), f"{Path(clip).stem[-15:]}\nf{first}-{last}\n{(last - first) * motion.frame_time:.1f} s",
                  fill=BLACK, font=font)
        for column, frame in enumerate(np.linspace(first, last, panels).round().astype(int)):
            corner = (label_width + column * size[0], top)
            draw_figure(draw, motion, positions[frame], corner, size, views(positions[frame], motion.names())[0], floor)
            draw.text((corner[0] + 3, corner[1] + 2), f"f{frame}", fill=(90, 90, 90), font=font)
    picture.save(out)


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("sheet")
    one.add_argument("clip")
    one.add_argument("out")
    one.add_argument("--first", type=int, default=1)
    one.add_argument("--last", type=int)
    one.add_argument("--panels", type=int, default=16)
    many = commands.add_parser("overview")
    many.add_argument("out")
    many.add_argument("clips", nargs="+")
    many.add_argument("--panels", type=int, default=12)
    arguments = parser.parse_args()
    if arguments.command == "sheet":
        sheet(arguments.clip, arguments.out, arguments.panels, arguments.first, arguments.last)
    else:
        overview(arguments.out, arguments.clips, arguments.panels)


if __name__ == "__main__":
    main()
