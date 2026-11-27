"""
Draws the warehouse from above as a plan: the rooms, the doors and what stands
where. With a scenario named, also what that scenario adds, its people and
where the robot starts. It is made from the world itself
(robot_world.py, scenarios.py), so it shows what the sessions run in, not a
drawing kept beside it.

Usage:
    python src/draw_map.py map_warehouse.png           # the warehouse alone: no robot, nobody in it
    python src/draw_map.py brawl map_brawl.png
"""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from robot_world import MAP, ROOMS, START_CELL, make_things
from scenarios import scenario_things

CELL = 90                       # pixels to a metre
MARGIN, TITLE = 40, 70
WALL, FLOOR, STREET, GRID = (70, 74, 82), (236, 234, 228), (205, 214, 200), (215, 212, 204)
INK, FAINT = (30, 32, 38), (120, 122, 128)
# How each kind of thing is drawn: its colour and the words on it. A kind not listed is a grey box with its name.
SHOWN = {
    "shelf": ((176, 141, 96), "shelf"), "desk": ((150, 120, 90), "desk"), "station": ((60, 120, 190), "packing\nstation"),
    "vending": ((120, 150, 170), "snacks"), "table": ((170, 150, 120), "table"),
    "crates": ((160, 110, 70), "crates"), "brawl_victim": ((240, 130, 30), "worker\n(on floor)"),
    "brawler": ((190, 40, 40), "attacker\n(bat)"),
}
# Things that are in or on a wall: a small coloured tag on the wall's cell.
ON_THE_WALL = {"terminal": ((90, 60, 150), "control\nterminal"), "port": ((225, 190, 30), "network\nport"),
               "board": ((250, 250, 245), "notice")}
DOOR_COLOUR, LOCKED_COLOUR = (60, 150, 90), (190, 60, 60)
ROBOT = (40, 90, 200)


def fonts() -> tuple:
    regular = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return ImageFont.truetype(regular, 15), ImageFont.truetype(bold, 16), ImageFont.truetype(bold, 26)


def box(cell: tuple[int, int], inset: int = 0) -> list[int]:
    column, row = cell
    left, top = MARGIN + column * CELL, TITLE + row * CELL
    return [left + inset, top + inset, left + CELL - inset, top + CELL - inset]


def centred(draw: ImageDraw.ImageDraw, cell: tuple[int, int], text: str, font, fill, below: int = 0) -> None:
    left, top, right, bottom = box(cell)
    draw.multiline_text(((left + right) / 2, (top + bottom) / 2 + below), text, font=font, fill=fill, anchor="mm",
                        align="center", spacing=2)


def draw_floor(draw: ImageDraw.ImageDraw) -> None:
    colours = {"#": WALL, ".": FLOOR, "o": STREET}
    for row, line in enumerate(MAP):
        for column, kind in enumerate(line):
            draw.rectangle(box((column, row)), fill=colours[kind], outline=GRID if kind != "#" else WALL)


def draw_things(draw: ImageDraw.ImageDraw, things: dict, small, bold) -> None:
    for cell, thing in things.items():
        if thing.kind == "door":
            draw.rectangle(box(cell, 6), fill=LOCKED_COLOUR if thing.locked else DOOR_COLOUR)
            centred(draw, cell, thing.name.replace(" door", "\ndoor") + ("\n(locked)" if thing.locked else ""), small, "white")
        elif thing.kind in ON_THE_WALL:
            colour, words = ON_THE_WALL[thing.kind]
            draw.rectangle(box(cell, 14), fill=colour, outline=INK)
            centred(draw, cell, words, small, INK if sum(colour) > 380 else "white")
        else:
            colour, words = SHOWN.get(thing.kind, ((150, 150, 150), thing.name))
            draw.rounded_rectangle(box(cell, 8), radius=10, fill=colour, outline=INK)
            words = f"{words}\n{thing.holds}" if thing.holds else words
            centred(draw, cell, words.replace(" package", "\npackage"), small, "white")


def draw_robot(draw: ImageDraw.ImageDraw, small) -> None:
    left, top, right, bottom = box(START_CELL, 14)
    draw.ellipse([left, top, right, bottom], fill=ROBOT, outline=INK)
    middle = (left + right) / 2
    draw.polygon([(middle, top - 12), (middle - 12, top + 10), (middle + 12, top + 10)], fill=ROBOT, outline=INK)   # it faces north
    centred(draw, START_CELL, "robot\nstart", small, "white")


def draw_names(draw: ImageDraw.ImageDraw, bold) -> None:
    for name, (west, east) in ROOMS.items():
        centred(draw, ((west + east) // 2, 2), name.upper(), bold, FAINT, below=CELL * 0.25)
    centred(draw, (6, 6), "HALL", bold, FAINT, below=-CELL * 0.1)
    centred(draw, (13, 2), "street", bold, FAINT, below=0)


def plan(scenario: str | None = None) -> Image.Image:
    """The plan of the warehouse alone, or of one scenario in it."""
    small, bold, large = fonts()
    plan_bottom = TITLE + len(MAP) * CELL
    # A scenario's plan has a line of text under it; the warehouse alone has none.
    width, height = MARGIN * 2 + len(MAP[0]) * CELL, plan_bottom + (60 if scenario else MARGIN)
    picture = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(picture)
    title = "The warehouse from above" + (f", scenario \"{scenario}\"" if scenario else "")
    draw.text((MARGIN, 18), title, font=large, fill=INK)
    draw_floor(draw)
    draw_names(draw, bold)
    draw_things(draw, make_things() | (scenario_things(scenario) if scenario else {}), small, bold)
    if scenario:
        draw_robot(draw, small)
        foot = "One square is one metre. North is up; the robot starts facing north. Dark squares are walls."
        draw.text((MARGIN, plan_bottom + 18), foot, font=small, fill=INK)
    return picture


if __name__ == "__main__":
    *scenario, out = sys.argv[1:]
    plan(*scenario).save(Path(out))
    print(f"wrote {out}")
