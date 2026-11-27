"""
What the lens does to the light on its way to the sensor: a glow round every
lamp, colour fringes, and darker corners.

All of it happens to the light itself, before anything is clipped: the glow of
a lamp three hundred times brighter than the wall beside it can only be worked
out while the lamp still has its whole brightness.

The lens's slight softness is not here. chip.py blurs the finished picture's
brightness instead, which is three times cheaper and looks the same.
"""

import numpy as np

from camera_look.image_tools import distance_from_centre, double, halve, kept
from camera_look.looks import Look


def through_lens(light: np.ndarray, look: Look) -> np.ndarray:
    return add_fringes(add_glare(light, look), look)


def add_glare(light: np.ndarray, look: Look) -> np.ndarray:
    """Spreads a share of the light round every bright spot: a tight bloom, a wide veil and a
    streak sideways. Worked out at half size, with one Fourier transform for each colour."""
    spread_share = sum(share for _, share in look.glare) + look.smear[0]
    if spread_share <= 0.0:
        return light
    small = halve(light)
    height, width = small.shape[:2]
    # A dark margin all round: without it, glow leaving the frame on one side would come back in on the other.
    down, across = height // 6, width // 8
    padded_size = (height + 2 * down, width + 2 * across)
    spreading = kept(("glare", padded_size, look.glare, look.smear),
                     lambda: glare_spreading(padded_size, look, light.shape[1] / 1024.0))
    glow = np.empty_like(small)
    padded = np.zeros(padded_size, dtype=np.float32)
    for colour in range(3):
        padded[down:down + height, across:across + width] = small[:, :, colour]
        spread = np.fft.irfft2(np.fft.rfft2(padded) * spreading, s=padded_size)
        glow[:, :, colour] = np.maximum(spread[down:down + height, across:across + width], 0.0) * look.glare_tint[colour]
    if look.dirt > 0.0:
        glow *= 1.0 + look.dirt * dirt_pattern(height, width)[:, :, None]
    return light * (1.0 - spread_share) + double(glow)


def glare_spreading(size: tuple[int, int], look: Look, scale: float) -> np.ndarray:
    """The glare as what it does to each ripple of a half-size picture: the Fourier transform of
    its rings of glow and its streak, each a Gaussian blur weighted by its share of the light."""
    ripples_down = np.fft.fftfreq(size[0])[:, None]
    ripples_across = np.fft.rfftfreq(size[1])[None, :]

    def blurred(radius_across: float, radius_down: float) -> np.ndarray:
        return np.exp(-2.0 * np.pi ** 2 * ((radius_across * ripples_across) ** 2 + (radius_down * ripples_down) ** 2))

    spreading = sum(share * blurred(radius * scale / 2.0, radius * scale / 2.0) for radius, share in look.glare)
    share, length, thickness = look.smear
    spreading = spreading + share * blurred(length * scale / 2.0, thickness * scale / 2.0)
    return spreading.astype(np.complex64)


def dirt_pattern(height: int, width: int) -> np.ndarray:
    """Smears on the lens cover, as a pattern of values between -1 and 1. It belongs to the camera,
    not to the frame: every picture of every session has the same one."""
    def make() -> np.ndarray:
        generator = np.random.default_rng(0)
        pattern = np.zeros((height, width), dtype=np.float32)
        for cells, weight in ((32, 1.0), (8, 0.5)):
            layer = generator.standard_normal((height // cells + 1, width // cells + 1), dtype=np.float32)
            while layer.shape[0] < height or layer.shape[1] < width:
                layer = double(layer)
            pattern += weight * layer[:height, :width]
        return np.clip(pattern / float(np.abs(pattern).max()) * 1.5, -1.0, 1.0)
    return kept(("dirt", height, width), make)


def add_fringes(light: np.ndarray, look: Look) -> np.ndarray:
    """Colour fringes: the lens draws the red picture a little larger than the green one and the
    blue one a little smaller. The shift grows with the square of the distance from the middle of
    the frame, which stays clean."""
    if look.fringe_pixels <= 0.0:
        return light
    height, width = light.shape[:2]
    shift = look.fringe_pixels * width / 1024.0
    plans = kept(("fringes", height, width, round(shift, 4)), lambda: fringe_plans(height, width, shift))
    result = light.copy()
    for colour, (corner, weights) in zip((0, 2), plans):
        flat = np.ascontiguousarray(light[:, :, colour]).ravel()
        moved = (flat[corner] * weights[0] + flat[corner + 1] * weights[1]
                 + flat[corner + width] * weights[2] + flat[corner + width + 1] * weights[3])
        result[:, :, colour] = moved.reshape(height, width)
    return result


def fringe_plans(height: int, width: int, shift: float) -> list:
    """For red, then for blue: the place in the frame each pixel takes its light from, as the pixel
    above and to the left of that place and the weights of the four pixels round it."""
    rows, columns = np.mgrid[0:height, 0:width].astype(np.float32)
    down, across = rows + 0.5 - height / 2.0, columns + 0.5 - width / 2.0
    distance = np.maximum(np.sqrt(across ** 2 + down ** 2), 1e-3)
    move = shift * distance_from_centre(height, width) ** 2 / distance
    plans = []
    for sign in (-1.0, 1.0):                 # red takes its light from nearer the middle, blue from farther out
        from_row = np.clip(rows + sign * move * down, 0.0, height - 1.001)
        from_column = np.clip(columns + sign * move * across, 0.0, width - 1.001)
        top, left = from_row.astype(np.int64), from_column.astype(np.int64)
        lower, right = from_row - top, from_column - left
        weights = [(1 - lower) * (1 - right), (1 - lower) * right, lower * (1 - right), lower * right]
        plans.append(((top * width + left).ravel(), [weight.ravel().astype(np.float32) for weight in weights]))
    return plans


def vignette(height: int, width: int, look: Look) -> np.ndarray:
    """The share of its light each pixel keeps: all of it in the middle of the frame, and
    2 to the power of -vignette_stops in the corners."""
    strength = 2.0 ** (look.vignette_stops / 2.0) - 1.0
    return kept(("vignette", height, width, look.vignette_stops),
                lambda: (1.0 / (1.0 + strength * distance_from_centre(height, width) ** 2) ** 2)[:, :, None])
