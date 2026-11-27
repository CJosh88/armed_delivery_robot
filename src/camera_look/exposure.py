"""
How bright the camera makes its picture: it measures the light in the frame and
picks the gain that brings it to middle grey. In a video the gain follows the
scene with a delay, so that turning from a dim corner to a lit wall takes the
camera a moment, as it does a real one.

A gain of 1 means the frame, as Blender rendered it, is middle grey on average.
"""

import math

import numpy as np

from camera_look.image_tools import distance_from_centre
from camera_look.sensor import LUMA

MIDDLE_GREY = 0.18            # where the frame's measured average is brought, with white at 1.0
CENTRE_COUNTS = 2.0           # how much more the middle of the frame counts than its edges
FOLLOWS_IN_SECONDS = 0.5      # in this time the gain covers 63 % of the way to where it should be (an estimate)
LEAVES_ALONE = 0.03           # differences under 3 % are not followed, so a scene at rest keeps a steady brightness


def metered_gain(small_light: np.ndarray) -> float:
    """The gain that brings the frame's average to middle grey. The average is taken of the signal
    as the sensor has it, clipped at white: a lamp in view counts as white and no more, however
    bright it is, while a large bright surface still darkens the rest. small_light is the frame
    at a reduced size."""
    luminance = small_light @ LUMA
    weight = 1.0 + (CENTRE_COUNTS - 1.0) * np.exp(-(distance_from_centre(*luminance.shape) / 0.5) ** 2)
    weight = (weight / weight.sum()).astype(np.float32)
    low, high = 1e-4, 1e6
    for _ in range(40):                          # closing in on the gain from both sides, by ratios
        middle = math.sqrt(low * high)
        if float((np.minimum(luminance * middle, 1.0) * weight).sum()) < MIDDLE_GREY:
            low = middle
        else:
            high = middle
    return math.sqrt(low * high)


class LaggingExposure:
    """The gain of a video camera. It starts where the first frame wants it and from then on
    moves, frame by frame, towards where each new frame wants it."""

    def __init__(self, seconds_per_frame: float):
        self.share_per_frame = 1.0 - math.exp(-seconds_per_frame / FOLLOWS_IN_SECONDS)
        self.gain: float | None = None           # None until the first frame has been seen

    def follow(self, wanted_gain: float) -> None:
        if self.gain is None:
            self.gain = wanted_gain
            return
        distance = math.log(wanted_gain) - math.log(self.gain)
        if abs(distance) > LEAVES_ALONE:
            self.gain = math.exp(math.log(self.gain) + self.share_per_frame * distance)
