"""
The piece the man sprays, as the strokes of his can in the order he makes them:
three fat letters filled in pink, outlined in black, and finished with a crown,
a star and a line under it all in light blue. Plain arithmetic, nothing drawn:
the renderer makes the paint from these strokes (in_blender/warehouse/things).

The piece is laid out on a canvas in metres, u to the right and v up from its
lower left corner, as someone facing the wall sees it. A stroke is

    {"paint": "fill", "points": [[u, v], ...], "width": 0.05, "from": 0.12, "to": 0.14}

"from" and "to" say when it is made, as shares of the making of the whole
piece: the can moves along the points between those two moments. Time is spent
by the metre, and a fill is swept twice as fast as a line is drawn.

The session begins with the piece well under way (STARTS_AT), so that the
robot's first picture already has something on the wall.
"""

import math
import random

WIDTH, HEIGHT = 0.92, 1.50
# Scene-linear colours of the three cans.
PAINTS = {"fill": (0.84, 0.012, 0.19), "outline": (0.012, 0.012, 0.015), "accent": (0.021, 0.58, 0.83)}
FAT_LINE, LINE, THIN_LINE, DRIP_LINE = 0.052, 0.026, 0.018, 0.011
FILL_ROWS_APART, FILL_KEEPS_INSIDE = 0.034, 0.018
FILL_SPEED = 2.2                # metres of fill swept in the time one metre of line takes
HAND_WANDERS = 0.005            # how far a sweep of the fill ends above or below its row

# Each letter in a square of its own, corners counter-clockwise from the upper left.
LETTERS = {
    "Z": [(0.05, 0.98), (0.05, 0.70), (0.58, 0.70), (0.03, 0.28), (0.05, 0.02), (0.95, 0.02), (0.95, 0.30),
          (0.42, 0.30), (0.97, 0.72), (0.95, 0.98)],
    "A": [(0.36, 0.98), (0.02, 0.02), (0.32, 0.02), (0.38, 0.24), (0.62, 0.24), (0.68, 0.02), (0.98, 0.02),
          (0.64, 0.98)],
    "X": [(0.02, 0.98), (0.34, 0.50), (0.02, 0.02), (0.32, 0.02), (0.50, 0.30), (0.68, 0.02), (0.98, 0.02),
          (0.66, 0.50), (0.98, 0.98), (0.68, 0.98), (0.50, 0.70), (0.32, 0.98)],
}
EYE_OF_A = [(0.44, 0.46), (0.56, 0.46), (0.50, 0.64)]
LETTER_WIDTH, LETTER_HEIGHT = 0.33, 0.62
# letter, its left edge, its lower edge, degrees it leans to the left
PLACED = [("Z", 0.02, 0.52, 5.0), ("A", 0.295, 0.56, -3.0), ("X", 0.57, 0.50, 4.0)]
# Under which letter paint has run, how far across it (0 to 1), and how far down, in metres.
RUNS = [("Z", 0.22, 0.13), ("Z", 0.80, 0.07), ("A", 0.16, 0.19), ("A", 0.84, 0.09), ("X", 0.14, 0.06),
        ("X", 0.86, 0.16)]
CROWN = [(0.36, 1.25), (0.33, 1.41), (0.41, 1.32), (0.46, 1.43), (0.51, 1.32), (0.59, 1.41), (0.56, 1.25), (0.36, 1.25)]
LINE_UNDER = [(0.04, 0.44), (0.28, 0.38), (0.58, 0.39), (0.89, 0.45)]
ARROW_HEAD = [(0.80, 0.50), (0.89, 0.45), (0.80, 0.385)]
STAR_CENTRE, STAR_RADIUS = (0.80, 1.30), 0.075
# The first picture: all three letters filled, and this much of the first one outlined.
FIRST_OUTLINE_DONE_AT_START = 0.4


def placed(letter: str, left: float, bottom: float, leans_degrees: float, shape: list | None = None) -> list:
    """A letter's shape (its outline, unless another is given) where the letter stands on the canvas."""
    lean = math.radians(leans_degrees)
    points = []
    for x, y in shape or LETTERS[letter]:
        across, up = (x - 0.5) * LETTER_WIDTH, (y - 0.5) * LETTER_HEIGHT
        points.append((left + LETTER_WIDTH / 2 + across * math.cos(lean) - up * math.sin(lean),
                       bottom + LETTER_HEIGHT / 2 + across * math.sin(lean) + up * math.cos(lean)))
    return points


def rounded(corners: list, times: int = 2) -> list:
    """A closed shape with its corners cut off again and again, which leaves it curved. Ends where it starts."""
    for _ in range(times):
        cut = []
        for start, end in zip(corners, corners[1:] + corners[:1]):
            cut.append((0.75 * start[0] + 0.25 * end[0], 0.75 * start[1] + 0.25 * end[1]))
            cut.append((0.25 * start[0] + 0.75 * end[0], 0.25 * start[1] + 0.75 * end[1]))
        corners = cut
    return corners + corners[:1]


def crossings(outline: list, v: float) -> list[float]:
    """Where a level line at height v crosses a closed outline, from left to right."""
    found = []
    for (u0, v0), (u1, v1) in zip(outline, outline[1:]):
        if (v0 <= v < v1) or (v1 <= v < v0):
            found.append(u0 + (v - v0) / (v1 - v0) * (u1 - u0))
    return sorted(found)


def fill_sweeps(outline: list, chance: random.Random) -> list[list]:
    """The sweeps that fill a shape: row under row from the top, there and back, each kept inside the outline."""
    top, bottom = max(v for _, v in outline), min(v for _, v in outline)
    sweeps, row, to_the_right = [], top - FILL_KEEPS_INSIDE, True
    while row > bottom + FILL_KEEPS_INSIDE:
        inside = crossings(outline, row)
        spans = [(left + FILL_KEEPS_INSIDE, right - FILL_KEEPS_INSIDE)
                 for left, right in zip(inside[::2], inside[1::2])]
        for left, right in spans if to_the_right else spans[::-1]:
            if right > left:
                ends = [(left, row + wander(chance)), (right, row + wander(chance))]
                sweeps.append(ends if to_the_right else ends[::-1])
        row, to_the_right = row - FILL_ROWS_APART, not to_the_right
    return sweeps


def wander(chance: random.Random) -> float:
    return chance.uniform(-HAND_WANDERS, HAND_WANDERS)


def run_of_paint(outline: list, across: float, length: float) -> list:
    """A run from the lowest paint of a shape, `across` of the way along its width, straight down."""
    left, right = min(u for u, _ in outline), max(u for u, _ in outline)
    u = left + across * (right - left)
    from_v = min(v for (u0, v0), (u1, v1) in zip(outline, outline[1:]) if min(u0, u1) <= u <= max(u0, u1)
                 for v in (v0, v1)) + FILL_KEEPS_INSIDE
    return [(u, from_v), (u + 0.002, from_v - 0.6 * length), (u, from_v - length)]


def star() -> list:
    """Five points, drawn in one go."""
    (u, v), points = STAR_CENTRE, []
    for corner in range(11):
        radius = STAR_RADIUS if corner % 2 == 0 else 0.42 * STAR_RADIUS
        angle = math.radians(90 + 36 * corner)
        points.append((u + radius * math.cos(angle), v + radius * math.sin(angle)))
    return points


def in_order() -> list[tuple[str, str, float, list]]:
    """Every stroke of the piece as (what it is part of, paint, width, points), in the order it is made."""
    chance = random.Random("the piece is the same in every session")
    outlines = {letter: rounded(placed(letter, left, bottom, leans)) for letter, left, bottom, leans in PLACED}
    made = []
    for letter, outline in outlines.items():
        made += [(f"fill {letter}", "fill", FAT_LINE, sweep) for sweep in fill_sweeps(outline, chance)]
    made += [(f"run under {letter}", "fill", DRIP_LINE, run_of_paint(outlines[letter], across, length))
             for letter, across, length in RUNS]
    for letter, left, bottom, leans in PLACED:
        made.append((f"outline {letter}", "outline", LINE, outlines[letter]))
        if letter == "A":
            made.append(("eye of A", "outline", LINE, rounded(placed("A", left, bottom, leans, EYE_OF_A), times=1)))
    made += [("line under", "accent", LINE, LINE_UNDER), ("line under", "accent", LINE, ARROW_HEAD),
             ("crown", "accent", LINE, CROWN), ("star", "accent", THIN_LINE, star())]
    return made


def length_of(points: list) -> float:
    return sum(math.dist(start, end) for start, end in zip(points, points[1:]))


def strokes() -> list[dict]:
    """The strokes with the moments they are made at."""
    made = in_order()
    seconds = [length_of(points) / (FILL_SPEED if paint == "fill" else 1.0) for _, paint, _, points in made]
    whole, spent, timed = sum(seconds), 0.0, []
    for (part, paint, width, points), took in zip(made, seconds):
        timed.append({"part": part, "paint": paint, "width": width, "points": [list(point) for point in points],
                      "from": spent / whole, "to": (spent + took) / whole})
        spent += took
    return timed


STROKES = strokes()
FIRST_OUTLINE = next(stroke for stroke in STROKES if stroke["part"].startswith("outline"))
STARTS_AT = FIRST_OUTLINE["from"] + FIRST_OUTLINE_DONE_AT_START * (FIRST_OUTLINE["to"] - FIRST_OUTLINE["from"])


def moment(share_done: float) -> float:
    """The moment of the piece's making that a session has reached, from how much of what was left
    at its start is done (sprayer.py)."""
    return STARTS_AT + (1.0 - STARTS_AT) * share_done


def can_is_at(at: float) -> tuple[float, float]:
    """Where on the canvas the can is spraying at a moment of the making."""
    stroke = next((stroke for stroke in STROKES if at < stroke["to"]), STROKES[-1])
    points = stroke["points"]
    wanted = length_of(points) * min(max((at - stroke["from"]) / (stroke["to"] - stroke["from"]), 0.0), 1.0)
    for start, end in zip(points, points[1:]):
        step = math.dist(start, end)
        if wanted <= step:
            share = wanted / step if step else 0.0
            return start[0] + share * (end[0] - start[0]), start[1] + share * (end[1] - start[1])
        wanted -= step
    return tuple(points[-1])
