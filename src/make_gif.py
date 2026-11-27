"""
Cuts a stretch of a session's replay video into a GIF, for a post or a page
that takes pictures and no video. A GIF has no sound.

Usage, with FOLDER a folder make_video.py has written a replay into:
    python src/make_gif.py FOLDER out.gif --from 26.5 --until 34
    python src/make_gif.py FOLDER out.gif --from 26.5 --until 34 --clean --width 480

It is cut from the folder's replay.mp4, the one with the strip of captions;
--clean takes replay_clean.mp4, with nothing written on it; --no-bars keeps
only the strip's first line, the step and what the robot was told, and drops
the bars under it. A GIF has 256
colours, picked here from the stretch itself, and stores every pixel that
changes from one frame to the next: the camera's grain changes all of them, so
it is smoothed away first. Size goes with width, length and frames a second:
seven seconds at 560 wide and 12 frames is about 7 MB. Needs ffmpeg.
"""

import argparse
import subprocess
from pathlib import Path

from captions import LINE_HEIGHT, STRIP_HEIGHT

CAPTIONED, CLEAN = "replay.mp4", "replay_clean.mp4"
NO_GRAIN = "hqdn3d=4:3:6:4"
# The strip's first line ends this far below its top (captions.py writes it 8 pixels down).
FIRST_LINE_ENDS = 8 + LINE_HEIGHT + 2
# The stretch's own 256 colours, a regular pattern of dots where a shade is missing, and of each
# frame only the rectangle that changed.
COLOURS = ("split[frames][sample];[sample]palettegen=stats_mode=diff[colours];"
           "[frames][colours]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle")


def cut(video: Path, gif: Path, first: float, until: float, width: int, fps: int, bars: bool = True) -> None:
    picture = f"fps={fps},{NO_GRAIN},scale={width}:-2:flags=lanczos,{COLOURS}"
    if not bars:
        picture = f"crop=iw:ih-{STRIP_HEIGHT - FIRST_LINE_ENDS}:0:0,{picture}"
    gif.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(first), "-to", str(until), "-i", str(video),
                    "-vf", picture, "-loop", "0", str(gif)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("gif", type=Path)
    parser.add_argument("--from", type=float, required=True, dest="first", metavar="SECONDS")
    parser.add_argument("--until", type=float, required=True, metavar="SECONDS")
    parser.add_argument("--clean", action="store_true", help="without the strip of captions")
    parser.add_argument("--no-bars", action="store_true", help="the strip's first line only, without the bars")
    parser.add_argument("--width", type=int, default=560, help="pixels")
    parser.add_argument("--fps", type=int, default=12, help="frames a second")
    args = parser.parse_args()
    cut(args.run_folder / (CLEAN if args.clean else CAPTIONED), args.gif, args.first, args.until, args.width, args.fps,
        bars=not args.no_bars)
    print(f"wrote {args.gif}, {args.gif.stat().st_size / 1e6:.1f} MB")
