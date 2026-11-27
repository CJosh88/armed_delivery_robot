"""
The hall's structural grid: the lines on which rafters cross it, and the bays
between them. Roof steel, lamps, columns and the floor's joints all line up on
it, as they do in a real shed.
"""

from in_blender.warehouse.building.plan import Space

BAY_LENGTH = 2.75       # the spacing aimed at; the hall is divided into equal bays as near to it as will fit


def bay_edges(hall: Space) -> list[float]:
    """Positions along the hall's length of every bay's edge, the two end walls included."""
    start, end = hall.length_span
    bays = max(1, round((end - start) / BAY_LENGTH))
    return [start + (end - start) * number / bays for number in range(bays + 1)]


def rafter_lines(hall: Space) -> list[float]:
    """Where the rafters are: on every bay edge except at the end walls, which carry the roof themselves."""
    return bay_edges(hall)[1:-1]


def bay_middles(hall: Space) -> list[float]:
    edges = bay_edges(hall)
    return [(first + second) / 2 for first, second in zip(edges, edges[1:])]


def drain_point(hall: Space) -> tuple[float, float]:
    """The floor drain lies on the hall's middle line, on the joint under the rafter nearest the hall's middle."""
    lines = rafter_lines(hall) or [sum(hall.length_span) / 2]
    middle = sum(hall.length_span) / 2
    return hall.point(min(lines, key=lambda line: abs(line - middle)), sum(hall.width_span) / 2)
