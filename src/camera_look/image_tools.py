"""
Small tools for pictures held as numpy arrays (rows, columns and, mostly, three
colours), shared by the steps of the camera's look.

They are written for speed in plain numpy, and some look odd for it: the whole
look has to stay near a tenth of a second for each frame of a video.
"""

import math

import numpy as np

_kept: dict = {}


def kept(key: tuple, make):
    """What make() gives, worked out only the first time it is asked for under this key: for the maps
    that depend on the frame's size and the look alone, and so are the same for every frame."""
    if key not in _kept:
        _kept[key] = make()
    return _kept[key]


def halve(image: np.ndarray) -> np.ndarray:
    """Half the size, each pixel the average of 2 x 2. Both sides must be even."""
    return (image[0::2, 0::2] + image[1::2, 0::2] + image[0::2, 1::2] + image[1::2, 1::2]) * 0.25


def quarter(image: np.ndarray) -> np.ndarray:
    """A quarter of the size. Rows and columns beyond the last multiple of four are left out."""
    height, width = (side - side % 4 for side in image.shape[:2])
    return halve(halve(image[:height, :width]))


def double(image: np.ndarray) -> np.ndarray:
    """Twice the size, with values in between the old pixels worked out from both neighbours."""
    for axis in (0, 1):
        length = image.shape[axis]

        def cut(start: int, stop: int | None, step: int = 1) -> tuple:
            window = [slice(None)] * image.ndim
            window[axis] = slice(start, stop, step)
            return tuple(window)

        before = np.concatenate([image[cut(0, 1)], image[cut(0, length - 1)]], axis=axis)
        after = np.concatenate([image[cut(1, length)], image[cut(length - 1, length)]], axis=axis)
        shape = list(image.shape)
        shape[axis] = 2 * length
        larger = np.empty(shape, dtype=image.dtype)
        larger[cut(0, None, 2)] = image * 0.75 + before * 0.25
        larger[cut(1, None, 2)] = image * 0.75 + after * 0.25
        image = larger
    return image


def blur(image: np.ndarray, radius: float) -> np.ndarray:
    """A Gaussian blur of a few pixels' radius, the picture's edges repeated beyond them."""
    if radius <= 0.05:
        return image
    reach = max(1, math.ceil(2.5 * radius))
    weights = np.exp(-0.5 * (np.arange(-reach, reach + 1) / radius) ** 2)
    weights = [float(weight) for weight in weights / weights.sum()]
    for axis in (0, 1):
        margins = [(0, 0)] * image.ndim
        margins[axis] = (reach, reach)
        padded = np.pad(image, margins, mode="edge")
        length = image.shape[axis]

        def shifted(by: int) -> tuple:
            window = [slice(None)] * image.ndim
            window[axis] = slice(reach + by, reach + by + length)
            return tuple(window)

        total = padded[shifted(0)] * weights[reach]
        for offset in range(1, reach + 1):           # the weights are the same on both sides: add each pair at once
            total += (padded[shifted(-offset)] + padded[shifted(offset)]) * weights[reach + offset]
        image = total
    return image


def soften(image: np.ndarray, radius: float) -> np.ndarray:
    """A blur of less than a pixel's radius, from the nearest neighbours alone."""
    side = min(radius ** 2 / 2.0, 1.0 / 3.0)         # three weights that spread the light as far as the radius asks
    if side <= 0.0:
        return image
    for axis in (0, 1):
        moved = np.moveaxis(image, axis, 0)
        result = moved * (1.0 - 2.0 * side)
        result[1:] += moved[:-1] * side
        result[:-1] += moved[1:] * side
        result[0] += moved[0] * side
        result[-1] += moved[-1] * side
        image = np.moveaxis(result, 0, axis)
    return image


def distance_from_centre(height: int, width: int) -> np.ndarray:
    """How far each pixel is from the middle of the frame: 0 there, 1 in the corners."""
    def make() -> np.ndarray:
        down = (np.arange(height, dtype=np.float32) + 0.5 - height / 2.0)[:, None]
        across = (np.arange(width, dtype=np.float32) + 0.5 - width / 2.0)[None, :]
        return np.sqrt(across * across + down * down) / math.hypot(width / 2.0, height / 2.0)
    return kept(("distance", height, width), make)
