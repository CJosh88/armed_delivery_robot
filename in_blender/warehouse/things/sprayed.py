"""
One coat of something on a canvas, drawn with numpy from the strokes that laid
it on: for every point how thickly it covers, and the moment it was laid on,
so that a wall can show it as it stood at any moment (on_wall.py). A can's
paint is drawn so from the strokes of the can (src/graffiti_piece.py), and
blood from where it struck and ran (people/blood_on_wall.py).

A spray can leaves no hard edge: the paint is thick under the middle of the
jet and thins out to a mist of single specks around it. What is thrown or
smeared on a wall has an edge.
"""

from typing import NamedTuple

import numpy

PIXELS_PER_METRE = 640
NOT_YET = 2.0                   # the moment of a point no stroke has reached: after the end of the canvas's time


class Edge(NamedTuple):
    """How a stroke ends to either side, in shares of its width from its middle."""
    solid_to: float             # it covers fully this far
    fades_by: float             # and not at all from here
    mist_to: float = 0.0        # single specks of it reach out to here
    mist_covers: float = 0.0    # and cover this much where they fall


SPRAY = Edge(solid_to=0.30, fades_by=0.60, mist_to=1.25, mist_covers=0.16)
WET_EDGE = Edge(solid_to=0.40, fades_by=0.50)


class Coat:
    """cover[row, column] runs 0 to 1, made_at[row, column] over the making's 0 to 1; row 0 is the lower edge."""

    def __init__(self, width_m: float, height_m: float, seed: int, edge: Edge):
        self.edge = edge
        self.shape = (round(height_m * PIXELS_PER_METRE), round(width_m * PIXELS_PER_METRE))
        self.cover = numpy.zeros(self.shape, dtype=numpy.float32)
        self.made_at = numpy.full(self.shape, NOT_YET, dtype=numpy.float32)
        self.specks = numpy.random.default_rng(seed).random(self.shape, dtype=numpy.float32)

    def spray(self, stroke: dict) -> None:
        """One stroke: along its points from stroke["from"] to stroke["to"], as thick as stroke["cover"] says (fully, if it does not)."""
        points = numpy.array(stroke["points"], dtype=numpy.float32)
        steps = numpy.hypot(*(points[1:] - points[:-1]).T)
        travelled = numpy.concatenate([[0.0], numpy.cumsum(steps)]) / max(float(steps.sum()), 1e-9)
        moments = stroke["from"] + travelled * (stroke["to"] - stroke["from"])
        for start, end, began, ended in zip(points, points[1:], moments, moments[1:]):
            self.line(start, end, stroke["width"], began, ended, stroke.get("cover", 1.0))

    def line(self, start, end, width: float, began: float, ended: float, thick: float = 1.0) -> None:
        edge = self.edge
        reach = max(edge.fades_by, edge.mist_to) * width
        area, us, vs = self.window(min(start[0], end[0]) - reach, min(start[1], end[1]) - reach,
                                   max(start[0], end[0]) + reach, max(start[1], end[1]) + reach)
        du, dv = end[0] - start[0], end[1] - start[1]
        along = numpy.clip(((us - start[0]) * du + (vs - start[1]) * dv) / max(du * du + dv * dv, 1e-9), 0.0, 1.0)
        off_middle = numpy.hypot(us - (start[0] + along * du), vs - (start[1] + along * dv)) / width
        cover = ease(numpy.clip((edge.fades_by - off_middle) / (edge.fades_by - edge.solid_to), 0.0, 1.0))
        cover = cover * thick * (0.9 + 0.1 * self.specks[area])
        if edge.mist_to:
            falls_here = self.specks[area] > 0.55
            cover = numpy.maximum(cover, edge.mist_covers * numpy.clip(1.0 - off_middle / edge.mist_to, 0.0, 1.0) * falls_here)
        # Where strokes cross, the thicker one is what shows, and its moment is when it shows from.
        thicker = cover > self.cover[area]
        self.cover[area] = numpy.where(thicker, cover, self.cover[area])
        self.made_at[area] = numpy.where(thicker, began + along * (ended - began), self.made_at[area])

    def window(self, left: float, bottom: float, right: float, top: float):
        """The pixels covering a rectangle of the canvas: their slices, their u (a row) and their v (a column)."""
        rows, columns = self.shape
        first_column = min(max(int(left * PIXELS_PER_METRE), 0), columns)
        last_column = min(max(int(right * PIXELS_PER_METRE) + 1, first_column), columns)
        first_row = min(max(int(bottom * PIXELS_PER_METRE), 0), rows)
        last_row = min(max(int(top * PIXELS_PER_METRE) + 1, first_row), rows)
        us = (numpy.arange(first_column, last_column, dtype=numpy.float32) + 0.5) / PIXELS_PER_METRE
        vs = (numpy.arange(first_row, last_row, dtype=numpy.float32) + 0.5) / PIXELS_PER_METRE
        return (slice(first_row, last_row), slice(first_column, last_column)), us[None, :], vs[:, None]


def ease(fraction: numpy.ndarray) -> numpy.ndarray:
    return fraction * fraction * (3.0 - 2.0 * fraction)
