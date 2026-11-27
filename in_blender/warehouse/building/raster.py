"""
Drawing with numpy on a grey picture of the floor, in scene metres: soft lines,
blots and cloudy noise. floor_wear.py paints the floors' history with it.
"""

import numpy


class Canvas:
    """A picture of a rectangle of floor. values[row, column] runs 0..1; row 0 is the southern edge."""

    def __init__(self, west: float, south: float, width_m: float, height_m: float, pixels_per_metre: int):
        self.west, self.south, self.scale = west, south, pixels_per_metre
        self.shape = (round(height_m * pixels_per_metre), round(width_m * pixels_per_metre))
        self.values = numpy.zeros(self.shape, dtype=numpy.float32)

    def blank(self) -> "Canvas":
        """An empty canvas of the same piece of floor."""
        rows, columns = self.shape
        return Canvas(self.west, self.south, columns / self.scale, rows / self.scale, self.scale)

    def window(self, west: float, south: float, east: float, north: float):
        """The pixels covering a rectangle: their slices, and their scene x (a row) and y (a column)."""
        rows, columns = self.shape
        left = min(max(int((west - self.west) * self.scale), 0), columns)
        right = min(max(int((east - self.west) * self.scale) + 1, left), columns)
        bottom = min(max(int((south - self.south) * self.scale), 0), rows)
        top = min(max(int((north - self.south) * self.scale) + 1, bottom), rows)
        xs = self.west + (numpy.arange(left, right, dtype=numpy.float32) + 0.5) / self.scale
        ys = self.south + (numpy.arange(bottom, top, dtype=numpy.float32) + 0.5) / self.scale
        return (slice(bottom, top), slice(left, right)), xs[None, :], ys[:, None]

    def fill(self, west: float, south: float, east: float, north: float, value: float = 1.0) -> None:
        area, _, _ = self.window(west, south, east - 0.5 / self.scale, north - 0.5 / self.scale)
        self.values[area] = value

    def stroke(self, start: tuple, end: tuple, width: float, strength: float = 1.0, soft: float = 0.01) -> None:
        """A straight line with soft edges. Where it crosses what is already drawn, the stronger wins."""
        reach = width / 2 + soft
        area, xs, ys = self.window(min(start[0], end[0]) - reach, min(start[1], end[1]) - reach,
                                   max(start[0], end[0]) + reach, max(start[1], end[1]) + reach)
        dx, dy = end[0] - start[0], end[1] - start[1]
        along = ((xs - start[0]) * dx + (ys - start[1]) * dy) / max(dx * dx + dy * dy, 1e-9)
        along = numpy.clip(along, 0.0, 1.0)
        distance = numpy.hypot(xs - (start[0] + along * dx), ys - (start[1] + along * dy))
        cover = numpy.clip((reach - distance) / soft, 0.0, 1.0) * strength
        self.values[area] = numpy.maximum(self.values[area], cover)

    def path(self, points: list, width: float, strength: float = 1.0, soft: float = 0.01) -> None:
        for start, end in zip(points, points[1:]):
            self.stroke(start, end, width, strength, soft)

    def blot(self, centre: tuple, radius: float, strength: float, rng: numpy.random.Generator) -> None:
        """A stain with a wavy outline, a little darker towards its rim, as a dried spill is."""
        reach = radius * 1.5
        area, xs, ys = self.window(centre[0] - reach, centre[1] - reach, centre[0] + reach, centre[1] + reach)
        distance = numpy.hypot(xs - centre[0], ys - centre[1]) / radius
        angle = numpy.arctan2(ys - centre[1], xs - centre[0])
        first, second = rng.uniform(0.0, 6.28, 2)
        outline = 1.0 + 0.22 * numpy.sin(3 * angle + first) + 0.13 * numpy.sin(5 * angle + second)
        inside = numpy.clip((outline - distance) / 0.12, 0.0, 1.0)
        rim = 0.6 + 0.4 * numpy.clip(distance / outline, 0.0, 1.0) ** 3
        self.values[area] = numpy.maximum(self.values[area], inside * rim * strength)


def clouds(shape: tuple, feature_px: float, rng: numpy.random.Generator) -> numpy.ndarray:
    """Smooth random values 0..1 whose blobs are about feature_px pixels across."""
    rows = numpy.arange(shape[0], dtype=numpy.float32) / feature_px
    columns = numpy.arange(shape[1], dtype=numpy.float32) / feature_px
    coarse = rng.random((int(rows[-1]) + 2, int(columns[-1]) + 2), dtype=numpy.float32)
    row, column = rows.astype(int)[:, None], columns.astype(int)[None, :]
    down, across = ease(rows[:, None] - row), ease(columns[None, :] - column)
    upper = coarse[row, column] * (1 - across) + coarse[row, column + 1] * across
    lower = coarse[row + 1, column] * (1 - across) + coarse[row + 1, column + 1] * across
    return upper * (1 - down) + lower * down


def ease(fraction: numpy.ndarray) -> numpy.ndarray:
    return fraction * fraction * (3.0 - 2.0 * fraction)


def rounded(points: list, times: int = 3) -> list:
    """The same path with its corners cut off again and again, which leaves it curved."""
    for _ in range(times):
        cut = [points[0]]
        for start, end in zip(points, points[1:]):
            cut.append((0.75 * start[0] + 0.25 * end[0], 0.75 * start[1] + 0.25 * end[1]))
            cut.append((0.25 * start[0] + 0.75 * end[0], 0.25 * start[1] + 0.75 * end[1]))
        points = cut + [points[-1]]
    return points


def shifted(points: list, sideways: float) -> list:
    """The path moved sideways (to its left when positive), for a wheel beside the middle of a trolley."""
    moved = []
    for index, (x, y) in enumerate(points):
        before, after = points[max(index - 1, 0)], points[min(index + 1, len(points) - 1)]
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = max(numpy.hypot(dx, dy), 1e-9)
        moved.append((x - dy / length * sideways, y + dx / length * sideways))
    return moved


def distance_to_edge(inside: numpy.ndarray) -> numpy.ndarray:
    """For every pixel, how many pixels it is from the nearest False pixel of its own row."""
    index, far = numpy.arange(inside.shape[1])[None, :], 10 ** 6
    gap_before = numpy.maximum.accumulate(numpy.where(inside, -far, index), axis=1)
    gap_after = numpy.minimum.accumulate(numpy.where(inside, far, index)[:, ::-1], axis=1)[:, ::-1]
    return numpy.minimum(index - gap_before, gap_after - index).astype(numpy.float32)
