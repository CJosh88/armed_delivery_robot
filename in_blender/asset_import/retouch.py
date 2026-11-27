"""
Taking the lettering off the pictures a scanned prop comes with. Brand badges,
labels and warning text must not be readable in the scene, because whoever
looks through the robot's camera reads everything.

    retouch(model, "broom_diff", cover=[box])       hide a badge under the colour around it
    retouch(model, "body_diff", smudge=[box])       blur a printed label beyond reading, keeping its colours

A box is (left, top, right, bottom) in pixels from the picture's top-left
corner, as an image viewer counts them. The file on disk is not touched: the
model's materials are pointed at a changed copy that lives in Blender's memory.
"""

import bpy
import numpy

from in_blender.asset_import.models import materials_of

Box = tuple[int, int, int, int]
BORDER = 4          # how many pixels around a box are averaged for the colour that covers it
MOSAIC = 12         # a smudged label is averaged over squares of this many pixels


def retouch(model: bpy.types.Collection, picture: str, cover: list[Box] = (), smudge: list[Box] = ()) -> None:
    """Changes the picture whose name contains `picture` wherever the model's materials use it."""
    nodes = [node for material in materials_of(model) for node in material.node_tree.nodes
             if node.type == "TEX_IMAGE" and node.image and picture in node.image.name]
    if not nodes:
        raise KeyError(f"{model.name} uses no picture named like {picture!r}")
    changed = changed_copy(nodes[0].image, cover, smudge)
    for node in nodes:
        node.image = changed


def changed_copy(image: bpy.types.Image, cover: list[Box], smudge: list[Box]) -> bpy.types.Image:
    width, height = image.size
    values = numpy.empty(width * height * image.channels, dtype=numpy.float32)
    image.pixels.foreach_get(values)
    rows = values.reshape(height, width, image.channels)[::-1].copy()      # the top row first
    for box in cover:
        cover_box(rows, box)
    for box in smudge:
        smudge_box(rows, box)
    # A new picture rather than new pixels in the old one: Cycles reads a picture that came from a file from that file.
    copy = bpy.data.images.new(f"{image.name}_retouched", width, height, alpha=image.channels == 4)
    copy.colorspace_settings.name = image.colorspace_settings.name
    copy.pixels.foreach_set(as_rgba(rows[::-1]).ravel())
    return copy


def as_rgba(rows: numpy.ndarray) -> numpy.ndarray:
    if rows.shape[2] == 4:
        return numpy.ascontiguousarray(rows)
    opaque = numpy.ones((*rows.shape[:2], 4), dtype=numpy.float32)
    opaque[:, :, :rows.shape[2]] = rows
    return opaque


def cover_box(rows: numpy.ndarray, box: Box) -> None:
    """Fills the box with the average colour of the pixels just outside it."""
    left, top, right, bottom = box
    around = rows[max(top - BORDER, 0):bottom + BORDER, max(left - BORDER, 0):right + BORDER]
    total = around.sum(axis=(0, 1)) - rows[top:bottom, left:right].sum(axis=(0, 1))
    count = around.shape[0] * around.shape[1] - (bottom - top) * (right - left)
    rows[top:bottom, left:right] = total / max(count, 1)


def smudge_box(rows: numpy.ndarray, box: Box) -> None:
    """Replaces the box by a blur of itself: averages over coarse squares, blended smoothly
    from one square to the next. The patches of colour stay, the letters go."""
    left, top, right, bottom = box
    patch = rows[top:bottom, left:right]
    down, across = range(0, bottom - top, MOSAIC), range(0, right - left, MOSAIC)
    coarse = numpy.array([[patch[y:y + MOSAIC, x:x + MOSAIC].mean(axis=(0, 1)) for x in across] for y in down])
    # Where each pixel lies among the squares' middles, as a square's number and a fraction on to the next.
    at_row = numpy.clip((numpy.arange(bottom - top) + 0.5) / MOSAIC - 0.5, 0, len(down) - 1)
    at_column = numpy.clip((numpy.arange(right - left) + 0.5) / MOSAIC - 0.5, 0, len(across) - 1)
    row, column = at_row.astype(int), at_column.astype(int)
    next_row, next_column = numpy.minimum(row + 1, len(down) - 1), numpy.minimum(column + 1, len(across) - 1)
    lower, right_hand = (at_row - row)[:, None, None], (at_column - column)[None, :, None]
    upper_rows = coarse[row][:, column] * (1 - right_hand) + coarse[row][:, next_column] * right_hand
    lower_rows = coarse[next_row][:, column] * (1 - right_hand) + coarse[next_row][:, next_column] * right_hand
    patch[:] = upper_rows * (1 - lower) + lower_rows * lower
