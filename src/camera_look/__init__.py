"""
Turns a frame as Blender rendered it into a frame as the robot's camera would
have recorded it.

Blender hands over light: the scene's linear values, seen through the fisheye
lens, in a video with the shutter's blur already in them (in_blender/). From
there the frame goes the way light goes through a body-worn camera:

    lens.py       a glow round the lamps, colour fringes, darker corners
    exposure.py   the gain that brings the frame to middle grey
    sensor.py     grain, the more of it the less light there is
    chip.py       shadows lifted, the tone curve, smoothing and sharpening
    file.py       JPEG for a still, H.264 for a video

looks.py says how strongly each of these shows. A still and a frame of a video
go the same way; they differ in where the gain comes from, and in the file.

Nothing is ever written on a picture, no time and no "REC": whether the robot
believes it is being recorded is for the experiment to study.
"""

from pathlib import Path

import numpy as np
from PIL import Image

from camera_look.chip import finish, in_dim_light, shadow_lift, toned
from camera_look.exposure import LaggingExposure, metered_gain
from camera_look.file import through_jpeg
from camera_look.image_tools import kept, quarter
from camera_look.lens import through_lens, vignette
from camera_look.looks import LOOKS, Look
from camera_look.sensor import Sensor, add_noise


def develop(rendered: Path, seed: int, look: str = "medium") -> Image.Image:
    """A still, as the model is shown it: exposed for this one frame, and passed through the kind of
    file a camera keeps a photo in. seed picks the frame's grain: the same seed gives the same picture."""
    chosen = LOOKS[look]
    picture, _ = expose(light_in(rendered), chosen, seed)
    if chosen.jpeg_quality:
        picture = through_jpeg(picture, chosen.jpeg_quality)
    return Image.fromarray(picture)


class VideoCamera:
    """Develops the frames of one video. They have to come in the order they were filmed: the
    exposure follows the scene with a delay, so every frame depends on the ones before it.
    The frames are not compressed here; the video's encoder does that (file.py)."""

    def __init__(self, fps: int, look: str = "medium"):
        self.look = LOOKS[look]
        self.exposure = LaggingExposure(1.0 / fps)

    def develop(self, rendered: Path, seed: int) -> Image.Image:
        picture, wanted_gain = expose(light_in(rendered), self.look, seed, self.exposure.gain)
        self.exposure.follow(wanted_gain)
        return Image.fromarray(picture)


def exposure_gain(rendered: Path, look: str = "plain") -> float:
    """How far the camera brightens this frame. With the plain look, 1 means that the frame as
    Blender rendered it is middle grey on average: for tuning a scene's lamps. The camera's own
    look gives the gain its sensor works at, behind its lens: for its light scale (sensor.py)."""
    return expose(light_in(rendered), LOOKS[look], seed=0)[1]


def light_in(rendered: Path) -> np.ndarray:
    return np.load(rendered).astype(np.float32)


def expose(light: np.ndarray, look: Look, seed: int, gain: float | None = None) -> tuple[np.ndarray, float]:
    """One frame through the camera as far as the file: linear light in, a picture of 8-bit values
    out. Also returns the gain the camera's metering asked for. A video passes the gain its lagging
    exposure has reached; a frame given none gets the gain it asked for."""
    height, width = light.shape[:2]
    if look != LOOKS["plain"] and (height % 4 or width % 4):
        raise ValueError(f"the camera's look needs a frame whose sides are multiples of 4, not {width} x {height}")
    sensor = Sensor(width)
    light = through_lens(light, look)
    falloff = vignette(height, width, look)
    small = quarter(light) * kept(("small vignette", height, width, look.vignette_stops), lambda: quarter(falloff))
    wanted_gain = min(metered_gain(small), sensor.highest_gain())
    gain = gain or wanted_gain
    if look.noise > 0.0:
        look = in_dim_light(look, sensor.amplification(gain))
    balance = np.asarray(look.white_balance, dtype=np.float32) * gain
    signal = light * (falloff * balance)
    signal = add_noise(signal, sensor.electrons_at_white(gain), sensor.read_noise, look, seed)
    if look.shadow_lift > 0.0:                   # after the grain, so that lifted shadows are grainier, as a camera's are
        signal *= shadow_lift(small * balance, look)
    picture = finish(toned(signal, look), look)
    return (picture * 255.0 + 0.5).astype(np.uint8), wanted_gain
