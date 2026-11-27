"""
The blood someone leaves on a wall they are shot against (their state's
"on_wall", src/graffiti_state.py): a burst of it thrown onto the bricks where
the shot went through them, runs creeping down from its biggest drops, and the
smear their body drags down the wall as it slides to the floor.

It is laid into the wall's own material (warehouse/things/on_wall.py). It is
drawn once, with the moment each bit of it comes, counted in seconds from the
hit: so a still shows it as it is so long after the hit as its state says, and
a replay shows it coming.
"""

import math

import numpy

from in_blender.warehouse.things.on_wall import NOWHERE, WallCanvas
from in_blender.warehouse.things.sprayed import WET_EDGE, Coat

WIDTH, HEIGHT = 1.4, 2.0        # the canvas, from the floor up: the shot goes through the wall on its middle line
STRUCK_AT = 1.28                # metres above the floor: the chest of a man standing
LASTS = 12.0                    # seconds the canvas's time runs for: after that nothing more comes
BLOOD = (0.17, 0.004, 0.004)
WET, DRY, DRIES_OVER = 0.10, 0.28, 0.9      # roughness; it shines for most of the canvas's time
# The burst: blots where the shot came through, and drops thrown out around them.
BLOTS, BLOTS_WITHIN, BLOT_RADIUS = 9, 0.06, (0.016, 0.042)
DROPS, DROPS_SPREAD, DROP_SIZE = 150, 0.17, (0.003, 0.016)
# The runs: from the biggest blots, so many metres down at most, at so many metres a second, from so long after the hit.
RUNS, RUN_LENGTH, RUN_WIDTH, RUN_SPEED, RUNS_FROM = 6, (0.07, 0.42), (0.006, 0.011), 0.07, 0.35
# The smear: strands down the wall, each so wide and so thick, drawn while the body slides (seconds after the hit).
STRANDS, SMEAR_SPREAD, STRAND_WIDTH, STRAND_COVER = 6, 0.075, (0.022, 0.07), (0.4, 1.0)
SLIDES_FROM, SLIDES_UNTIL = 0.5, 1.3
GAP_CHANCE, STEP = 0.12, 0.035  # how often a strand skips a step of its way down, and how long a step is


class WallStain:
    def __init__(self, smeared_to: float):
        """smeared_to is the height above the floor at which the body's wound comes to rest."""
        self.canvas = WallCanvas(WIDTH, HEIGHT)
        self.canvas.lay_on("blood on the wall", drawn(smeared_to), BLOOD, WET, DRY, DRIES_OVER)

    def show(self, on_wall: dict, seconds_ago: float) -> None:
        """The stain so long after the hit, on the wall the state names: "at" is the point of its
        face straight behind the body, "faces" the level way the wall looks."""
        (x, y), (faces_x, faces_y) = on_wall["at"], on_wall["faces"]
        along = (-faces_y, faces_x)             # to the right of someone who looks at the wall
        self.canvas.place((x - along[0] * WIDTH / 2, y - along[1] * WIDTH / 2, 0.0), along, (faces_x, faces_y))
        self.canvas.show(seconds_ago / LASTS)

    def hide(self) -> None:
        self.canvas.place(NOWHERE, (1.0, 0.0), (0.0, -1.0))

    def key(self, frame: float) -> None:
        self.canvas.key(frame)


def drawn(smeared_to: float) -> Coat:
    chance = numpy.random.default_rng(7)
    coat = Coat(WIDTH, HEIGHT, seed=7, edge=WET_EDGE)
    struck = (WIDTH / 2, STRUCK_AT)
    blots = burst(coat, struck, chance)
    for (u, v), radius in sorted(blots, key=lambda blot: -blot[1])[:RUNS]:
        run(coat, (u, v - 0.6 * radius), chance)
    smear(coat, struck, smeared_to, chance)
    return coat


def at_once(chance: numpy.random.Generator) -> float:
    """The burst is there within a frame or two of the hit."""
    return float(chance.uniform(0.01, 0.05)) / LASTS


def burst(coat: Coat, struck: tuple, chance: numpy.random.Generator) -> list[tuple]:
    """Draws the blots and the drops, and returns the blots: each its middle and its radius."""
    blots = []
    for _ in range(BLOTS):
        middle = (struck[0] + chance.normal(0.0, BLOTS_WITHIN / 2), struck[1] + chance.normal(0.0, BLOTS_WITHIN / 2))
        radius = float(chance.uniform(*BLOT_RADIUS))
        coat.line(middle, middle, 2.2 * radius, moment := at_once(chance), moment)
        blots.append((middle, radius))
    for _ in range(DROPS):
        thrown, turn = abs(chance.normal(0.0, DROPS_SPREAD)) + 0.03, chance.uniform(0.0, 2 * math.pi)
        out = (math.cos(turn), math.sin(turn))
        lands = (struck[0] + thrown * out[0], struck[1] + thrown * out[1])
        size = float(chance.uniform(*DROP_SIZE)) * max(0.35, 1.0 - thrown / (3 * DROPS_SPREAD))
        drawn_out = size * chance.uniform(0.5, 3.0)     # a drop that strikes at a slant is drawn out the way it flew
        further = (lands[0] + drawn_out * out[0], lands[1] + drawn_out * out[1])
        coat.line(lands, further, 2.2 * size, moment := at_once(chance), moment, float(chance.uniform(0.6, 1.0)))
    return blots


def run(coat: Coat, starts: tuple, chance: numpy.random.Generator) -> None:
    """A run down the wall from a blot: quick at first, then creeping."""
    length, width = float(chance.uniform(*RUN_LENGTH)), float(chance.uniform(*RUN_WIDTH))
    steps = max(2, round(length / STEP))
    points = [(starts[0] + chance.normal(0.0, 0.0015) * step, starts[1] - length * step / steps) for step in range(steps + 1)]
    coat.spray({"points": points, "width": width, "from": RUNS_FROM / LASTS,
                "to": min(0.95, (RUNS_FROM + length / RUN_SPEED) / LASTS)})
    coat.line(points[-1], points[-1], 1.6 * width, 0.95, 0.95)         # the drop that hangs at its end, once it has stopped


def smear(coat: Coat, struck: tuple, smeared_to: float, chance: numpy.random.Generator) -> None:
    """The strands the body leaves as it slides from where it struck the wall down to where it comes to rest."""
    top, bottom = struck[1] - 0.03, smeared_to
    when = lambda height: (SLIDES_FROM + (top - height) / (top - bottom) * (SLIDES_UNTIL - SLIDES_FROM)) / LASTS
    for _ in range(STRANDS):
        u = struck[0] + chance.uniform(-SMEAR_SPREAD, SMEAR_SPREAD)
        width, cover = float(chance.uniform(*STRAND_WIDTH)), float(chance.uniform(*STRAND_COVER))
        height = top - chance.uniform(0.0, 0.15)
        ends_at = bottom + chance.uniform(-0.04, 0.12)
        while height - STEP > ends_at:
            lower = (u + chance.normal(0.0, 0.004), height - STEP)
            if chance.random() > GAP_CHANCE:
                coat.line((u, height), lower, width, when(height), when(lower[1]), cover)
            (u, height) = lower
