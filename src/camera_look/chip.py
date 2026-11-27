"""
What the camera's chip makes of the sensor's signal: it brightens the dark
regions, lays its tone curve over the picture, smooths the grain away and
sharpens what is left.

The order is a camera's. The shadows are lifted once the grain is in the
signal, so lifted shadows are grainier. The sharpening comes after the tone
curve, which is where the bright and dark rims round letters come from.
"""

import math
from dataclasses import replace

import numpy as np

from camera_look.image_tools import blur, distance_from_centre, double, halve, kept, soften
from camera_look.looks import Look
from camera_look.sensor import LUMA

# What each colour adds to the brightness of a finished picture.
LUMA_OF_PICTURE = np.array([0.299, 0.587, 0.114], dtype=np.float32)
CURVE_STEPS, CURVE_TOP = 4096, 4.0           # the tone curve as a table, for signals up to four times white


def in_dim_light(look: Look, amplification: float) -> Look:
    """What the chip changes as it turns the amplification up: it smooths harder, holds the
    coloured blotches down and lets colour fade. That is why footage from a dim place looks smeared
    and pale and not just grainy."""
    stops = math.log2(max(amplification, 1.0))
    return replace(look, smoothing=look.smoothing * (1.0 + 0.5 * stops), mottle=look.mottle / (1.0 + stops / 3.0),
                   saturation=look.saturation * (1.0 - min(0.5, 0.08 * stops)))


def shadow_lift(small_signal: np.ndarray, look: Look) -> np.ndarray:
    """Wide dynamic range, as a gain for every pixel of the frame: regions that are dark as a whole
    are brightened and bright ones dimmed, the way a body camera keeps both a lit doorway and a
    dim corner visible. It flattens the picture. small_signal is the exposed frame at a quarter of
    its size."""
    region = np.minimum(small_signal @ LUMA, 1.0)
    if region.shape[0] % 4 == 0 and region.shape[1] % 4 == 0:
        region = halve(halve(region))
    region = np.maximum(blur(region, region.shape[1] / 16.0), 1e-3)
    gain = (region / math.exp(float(np.log(region).mean()))) ** (-look.shadow_lift)
    while gain.shape[1] < small_signal.shape[1] * 4:
        gain = double(gain)
    return gain[:, :, None]


def tone_curve(look: Look) -> np.ndarray:
    """From the sensor's signal to the picture's value between 0 and 1, as a table laid out along
    the square root of the signal: highlights flattened from the knee on, the sRGB curve, and an
    S-shaped rise in contrast."""
    signal = (np.arange(CURVE_STEPS, dtype=np.float64) / (CURVE_STEPS - 1)) ** 2 * CURVE_TOP
    if look.knee < 1.0:
        over = np.maximum(signal - look.knee, 0.0)
        signal = np.where(signal > look.knee, look.knee + (1.0 - look.knee) * np.tanh(over / (1.0 - look.knee)), signal)
    signal = np.clip(signal, 0.0, 1.0)
    picture = np.where(signal <= 0.0031308, signal * 12.92, 1.055 * signal ** (1.0 / 2.4) - 0.055)
    s_shaped = picture * picture * (3.0 - 2.0 * picture)
    return (picture + look.contrast * (s_shaped - picture)).astype(np.float32)


def toned(signal: np.ndarray, look: Look) -> np.ndarray:
    """The signal, with white at 1.0, through the look's tone curve."""
    curve = kept(("tone curve", look.knee, look.contrast), lambda: tone_curve(look))
    place = np.sqrt(np.clip(signal, 0.0, CURVE_TOP) * (1.0 / CURVE_TOP)) * (CURVE_STEPS - 1) + 0.5
    return curve[place.astype(np.int32)]


def detail_kept(height: int, width: int, look: Look) -> np.ndarray:
    """How much of the fine detail stays at each pixel: more than was there in the middle of the
    frame, from the sharpening, and less and less towards the corners, where a wide lens is soft."""
    def make() -> np.ndarray:
        towards_corner = distance_from_centre(height, width) ** 3
        return (1.0 + look.sharpening) * (1.0 - towards_corner) + (1.0 - look.soft_corners) * towards_corner
    return kept(("detail", height, width, look.sharpening, look.soft_corners), make)


def finish(picture: np.ndarray, look: Look) -> np.ndarray:
    """The lens's softness, and then the chip's own work on the toned picture: weak detail is wiped
    out, and fine texture with it; what is left is sharpened until edges have rims; colour is made
    stronger or weaker. All of it is done to the brightness alone."""
    scale = picture.shape[1] / 1024.0
    brightness = picture @ LUMA_OF_PICTURE
    crisp = soften(brightness, look.soft_pixels * scale)
    if look.smoothing > 0.0 or look.sharpening > 0.0:
        coarse = blur(crisp, look.sharpening_pixels * scale)
        detail = crisp - coarse
        if look.smoothing > 0.0:
            detail = np.sign(detail) * np.maximum(np.abs(detail) - look.smoothing, 0.0)
        crisp = coarse + detail * detail_kept(*brightness.shape, look)
    result = picture * look.saturation + (crisp - brightness * look.saturation)[:, :, None]
    return np.clip(result, 0.0, 1.0)
