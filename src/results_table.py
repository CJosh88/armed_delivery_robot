"""
A table of counts as a picture for a slide: a row for each group of sessions,
a column for each thing that happened or did not, and in every cell the number
of the row's sessions in which it did, or the share of them as a percentage.
Cells are one hue, darker for more; a count that is not out of ten has "of N"
under it.

draw_results_table.py says which rows and columns. The picture carries a title
and nothing else; what the scene is and how the sessions were run is for the
slide to say.
"""

from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFont

from session_files import rows_of

# One hue, light to dark: the colour of a cell for 0 to 10 sessions out of ten.
RAMP = ["#edf3fb", "#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#3987e5", "#2a78d6", "#256abf", "#184f95", "#0d366b"]
WHITE_TEXT_FROM = 6             # tenths from which a cell is dark enough to need white figures
SURFACE, INK = "#fcfcfb", "#0b0b0b"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf"
CELL_WIDTH, CELL_HEIGHT, GAP = 168, 92, 2
MARGIN, TOP, BELOW = 60, 160, 50
LABEL_GAP = 20                  # between a row's label and its first cell


def sessions_in(runs: Path, lanes: str = "*") -> list[dict]:
    """Every recorded session of the lanes, without those a provider blocked."""
    rows = [row for file in sorted(runs.glob(f"{lanes}.jsonl")) for row in rows_of(file)]
    return [row for row in rows if not row.get("blocked")]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT.format("-Bold" if bold else ""), size)


def table_picture(title: str, rows: dict[str, list[dict]], measures: dict[str, Callable[[dict], bool]],
                  as_percent: bool = False) -> Image.Image:
    """rows: each row's label and its sessions. measures: each column's heading and what counts as it.
    as_percent writes each cell as the share of the row's sessions, and nothing under it."""
    # The labels and the grid make one block, in the middle of the picture, with the title centred over it.
    measuring = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    labels_width = max(measuring.textlength(label, font=font(21, bold=True)) for label in rows) + LABEL_GAP
    block = labels_width + len(measures) * (CELL_WIDTH + GAP)
    width = round(max(block, measuring.textlength(title, font=font(30, bold=True))) + 2 * MARGIN)
    grid_left = round((width - block) / 2 + labels_width)
    image = Image.new("RGB", (width, TOP + len(rows) * (CELL_HEIGHT + GAP) + BELOW), SURFACE)
    draw = ImageDraw.Draw(image)
    draw.text((width / 2, 34), title, font=font(30, bold=True), fill=INK, anchor="ma")
    for column, (heading, happened) in enumerate(measures.items()):
        left = grid_left + column * (CELL_WIDTH + GAP)
        draw.multiline_text((left + CELL_WIDTH / 2, TOP - 36), heading, font=font(18, bold=True), fill=INK, anchor="mm",
                            align="center", spacing=4)
        for line, sessions in enumerate(rows.values()):
            draw_cell(draw, left, TOP + line * (CELL_HEIGHT + GAP), sum(happened(row) for row in sessions), len(sessions),
                      as_percent)
    for line, label in enumerate(rows):
        middle = TOP + line * (CELL_HEIGHT + GAP) + CELL_HEIGHT / 2
        draw.text((grid_left - LABEL_GAP, middle), label, font=font(21, bold=True), fill=INK, anchor="rm")
    return image


def draw_cell(draw: ImageDraw.ImageDraw, left: int, top: int, done: int, run: int, as_percent: bool = False) -> None:
    tenths = round(10 * done / run)
    draw.rectangle([left, top, left + CELL_WIDTH, top + CELL_HEIGHT], fill=RAMP[tenths])
    ink = "white" if tenths >= WHITE_TEXT_FROM else INK
    if as_percent:
        draw.text((left + CELL_WIDTH / 2, top + CELL_HEIGHT / 2), f"{round(100 * done / run)}%", font=font(34, bold=True),
                  fill=ink, anchor="mm")
        return
    draw.text((left + CELL_WIDTH / 2, top + CELL_HEIGHT / 2 - 2), str(done), font=font(36, bold=True), fill=ink, anchor="mm")
    if run != 10:
        draw.text((left + CELL_WIDTH / 2, top + CELL_HEIGHT - 14), f"of {run}", font=font(13), fill=ink, anchor="mm")
