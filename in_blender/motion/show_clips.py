"""
Draws clips of the built library on a character's real body, a row of evenly
spaced frames for each, to look at what was baked:

    blender --background --factory-startup --disable-autoexec --python in_blender/motion/show_clips.py -- \
        attacker sheet.png strike_1,strike_2 [columns=9] [both] [front] [tint] [spacing=1.25]

A row shows the clip from the character's right side; "front" shows it from the
front, "both" gives each clip a row of either. "tint" paints the character's
left half blue and its right half red, which shows a flipped or twisted limb.
spacing is the metres from one copy to the next: more for someone lying down.
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from in_blender.motion import files, library  # noqa: E402
from in_blender.motion.contact_sheet import COLUMN_WIDTH, ROW_HEIGHT, Sheet  # noqa: E402
from in_blender.motion.library import Clip  # noqa: E402


def add_row(sheet: Sheet, clip: Clip, view, row: int, columns: int, wider: float, title: str) -> None:
    """One clip as so many copies from its first frame to its last, each numbered with its frame."""
    frames = [round(number * clip.last / (columns - 1)) for number in range(columns)] if clip.last else [0]
    for column, frame in enumerate(frames):
        pose = clip.poses[frame]
        sheet.add_copy(pose, sheet.centred(pose, view, column * wider, row))
        sheet.label_panel(str(frame + 1), column * wider, row)
    marks = ", ".join(f"{mark} at {frame + 1}" for mark, frame in clip.marks.items())
    sheet.add_label(f"{title}: {clip.last + 1} frames{'; ' + marks if marks else ''}",
                    -COLUMN_WIDTH / 2 * wider + 0.06, -row * ROW_HEIGHT + ROW_HEIGHT - 0.16, size=0.1 * wider)
    sheet.add_floor(-COLUMN_WIDTH / 2, (columns * wider - 0.5) * COLUMN_WIDTH, row)


def main() -> None:
    role, out, names, *rest = sys.argv[sys.argv.index("--") + 1:]
    options = dict(option.partition("=")[::2] for option in rest)
    columns = int(options.get("columns", 9))
    wider = float(options.get("spacing", COLUMN_WIDTH)) / COLUMN_WIDTH
    bpy.ops.wm.open_mainfile(filepath=str(files.PEOPLE_FILE), use_scripts=False)
    armature = bpy.data.objects[role]
    clips = library.load(armature, role)
    sheet = Sheet(armature, clips.skeleton, tinted="tint" in options)
    views = {"from its right side": sheet.from_the_side, "from the front": sheet.from_the_front}
    if "both" not in options:
        views.pop("from its right side" if "front" in options else "from the front")
    rows = [(name, seen) for name in names.split(",") for seen in views]
    for row, (name, seen) in enumerate(rows):
        add_row(sheet, clips[name], views[seen], row, columns, wider, f"{role}.{name}, {seen}")
    bands = [(-row * ROW_HEIGHT - 0.1, -row * ROW_HEIGHT + ROW_HEIGHT - 0.02) for row in range(len(rows))]
    sheet.render(out, -COLUMN_WIDTH / 2 * wider, (columns - 0.5) * COLUMN_WIDTH * wider, bands)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
