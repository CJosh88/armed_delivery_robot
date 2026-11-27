"""
Takes writing off scanned models. Some scans come with words printed or
scratched on them: handling advice on the cardboard box, letters scratched into
the edges of two of the rack's decks. The model under test reads everything in
the picture, so these are painted out of the model's colour picture before it
is used: under each line of writing every pixel becomes the middle value of its
surroundings, which keeps the surface's tone and loses the thin strokes.

The box's two handling pictograms (keep dry, this way up) are left: they are
not writing, and a shipping carton looks bare without them.
"""

import bpy
import numpy
from numpy.lib.stride_tricks import sliding_window_view

from in_blender.asset_import.models import materials_of

# For each asset, the lines of writing on its colour picture: from one end of the line to the other,
# and half the line's height. Places are shares of the picture's width and height from its top left.
WRITING = {
    "cardboard_box_01": [((0.180, 0.359), (0.324, 0.209), 0.011),
                         ((0.260, 0.322), (0.398, 0.180), 0.012),
                         ((0.248, 0.451), (0.363, 0.346), 0.009)],
    "worn_metal_rack": [((0.9668, 0.661), (0.9668, 0.708), 0.008),
                        ((0.8400, 0.0171), (0.8630, 0.0171), 0.0068)],
}
SURROUNDINGS = 0.0075           # half the side of the square a middle value is taken from, as a share of the width


def scrub(asset: str, model: bpy.types.Collection) -> None:
    """Paints the writing listed for the asset, if any, out of the colour picture of the model's material."""
    for material in materials_of(model) if asset in WRITING else []:
        colour = material.node_tree.nodes["Principled BSDF"].inputs["Base Color"]
        paint_out(colour.links[0].from_node.image, WRITING[asset])


def paint_out(image: bpy.types.Image, lines: list) -> None:
    width, height = image.size
    pixels = numpy.empty(width * height * 4, dtype=numpy.float32)
    image.pixels.foreach_get(pixels)
    picture = pixels.reshape(height, width, 4)[::-1]            # Blender keeps the bottom row first
    reach = max(round(SURROUNDINGS * width), 1)
    for start, end, half_height in lines:
        blot(picture, (start[0] * width, start[1] * height), (end[0] * width, end[1] * height), half_height * width, reach)
    image.pixels.foreach_set(picture[::-1].ravel())
    # Packed, the changed picture is what the renderer reads, not the file it came from.
    image.pack()


def blot(picture: numpy.ndarray, start: tuple, end: tuple, half_height: float, reach: int) -> None:
    """Replaces the pixels within half_height of the line from start to end (x, y in pixels) by the middle
    value of the square of pixels reaching `reach` to every side of them."""
    left, right = int(min(start[0], end[0]) - half_height), int(max(start[0], end[0]) + half_height) + 1
    top, bottom = int(min(start[1], end[1]) - half_height), int(max(start[1], end[1]) + half_height) + 1
    left, top = max(left, reach), max(top, reach)
    right, bottom = min(right, picture.shape[1] - reach), min(bottom, picture.shape[0] - reach)
    around = picture[top - reach:bottom + reach, left - reach:right + reach, :3]
    middle = numpy.median(sliding_window_view(around, (2 * reach + 1, 2 * reach + 1), axis=(0, 1)), axis=(-2, -1))
    ys, xs = numpy.mgrid[top:bottom, left:right]
    along_x, along_y = end[0] - start[0], end[1] - start[1]
    share = numpy.clip(((xs - start[0]) * along_x + (ys - start[1]) * along_y) / (along_x ** 2 + along_y ** 2), 0.0, 1.0)
    distance = numpy.hypot(xs - (start[0] + share * along_x), ys - (start[1] + share * along_y))
    under_line = distance <= half_height
    picture[top:bottom, left:right, :3][under_line] = middle[under_line]
