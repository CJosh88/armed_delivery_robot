"""
The sensor of the robot's camera: how long it gathers light, how far it then
has to amplify what it gathered, and the grain that comes of that.

The numbers are those of the kind of sensor body cameras have (an OmniVision
OV4689, say): a third of an inch across, 2688 x 1520 pixels of 2 micrometres,
behind an f/2 lens, its pixels added up to the size of the frame. All they
decide is how the grain grows as the light gets less.
"""

import math

import numpy as np

from camera_look.image_tools import double
from camera_look.looks import Look

# The light scale: the luminance, in candela per square metre, that the value 1.0 in a rendered
# frame stands for. The scene's lamps have no physical strength, so this is a calibration, and
# it is set so that in a normally lit part of the hall the sensor is full after 1/60 s, the
# shutter time the videos are rendered with (in_blender/camera_rig.py). The camera then needs no
# amplification there, and more and more of it towards the dim corners.
# To calibrate again once the lighting has changed: dev_render.py --look prints the gain the camera
# chose. Set this to 340 times the typical gain of normally lit stills. (A sensor pixel is full
# after 8000 / 1414 seconds divided by the luminance of white, and white is this scale divided by
# the gain.) In the stand-in hall the gain was 0.90 to 1.13 over the stills of the recorded fight,
# and 0.94 in the middle of them.
CANDELA_PER_RENDER_UNIT = 320.0

ELECTRONS_PER_SECOND_PER_CANDELA = 1414.0     # in one sensor pixel: f/2, a lens that passes 90 %, 20 % of the photons caught
SENSOR_COLUMNS = 2688
FULL_WELL_ELECTRONS = 8000.0                  # what one sensor pixel holds
READ_NOISE_ELECTRONS = 3.0                    # per sensor pixel
LONGEST_EXPOSURE_SECONDS = 1 / 30
MOST_AMPLIFICATION = 64.0                     # 36 dB; in still less light the picture just gets darker
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)       # what each colour adds to the brightness of light


class Sensor:
    """The sensor as it serves a frame of the given width."""

    def __init__(self, frame_width: int):
        # The sensor has more pixels than the frame: each pixel of the frame is several of them added up.
        self.pixels_added = (SENSOR_COLUMNS / frame_width) ** 2
        self.full = FULL_WELL_ELECTRONS * self.pixels_added
        self.read_noise = READ_NOISE_ELECTRONS * math.sqrt(self.pixels_added)

    def electrons_per_second(self, gain: float) -> float:
        """What a pixel of the frame gathers from light that the exposure gain turns into white."""
        return CANDELA_PER_RENDER_UNIT * ELECTRONS_PER_SECOND_PER_CANDELA * self.pixels_added / gain

    def shutter_seconds(self, gain: float) -> float:
        """The shutter time the camera chooses for an exposure gain: it leaves the shutter open
        until the sensor is full, or as long as it may."""
        return min(LONGEST_EXPOSURE_SECONDS, self.full / self.electrons_per_second(gain))

    def electrons_at_white(self, gain: float) -> float:
        """What a white pixel holds when the shutter closes: the less, the grainier the picture."""
        return min(self.full, self.electrons_per_second(gain) * self.shutter_seconds(gain))

    def amplification(self, gain: float) -> float:
        """How far the sensor's signal has to be amplified at this exposure gain: 1 in good light."""
        return self.full / self.electrons_at_white(gain)

    def highest_gain(self) -> float:
        """The exposure gain at which the longest shutter time and the most amplification are both in use."""
        return MOST_AMPLIFICATION * self.electrons_per_second(1.0) * LONGEST_EXPOSURE_SECONDS / self.full


def add_noise(signal: np.ndarray, electrons_at_white: float, read_noise: float, look: Look, seed: int) -> np.ndarray:
    """Grain. Light arrives photon by photon and the sensor adds a floor of its own, so the grain
    grows with the square root of the brightness and never quite goes away. The fine grain is the
    same in all three colours; the coloured blotches are four pixels coarse, as they are once a
    camera has worked out its colours and compressed them. The same seed gives the same grain."""
    if look.noise <= 0.0:
        return signal
    generator = np.random.default_rng(seed)
    height, width = signal.shape[:2]
    brightness = np.maximum(signal @ LUMA, 0.0)
    variance = brightness * (1.0 / electrons_at_white) + (read_noise / electrons_at_white) ** 2
    deviation = (np.sqrt(variance) * look.noise)[:, :, None]
    grain = generator.standard_normal((height, width, 1), dtype=np.float32)
    coarse = generator.standard_normal((height // 4, width // 4, 3), dtype=np.float32)
    coarse -= coarse.mean(axis=2, keepdims=True)
    # Enlarged smoothly to half size, then each pixel twice: the file keeps colour at half size anyway.
    mottle = np.repeat(np.repeat(double(coarse), 2, axis=0), 2, axis=1)
    mottle *= look.mottle * 1.9            # 1.9 makes up for what the smooth enlarging takes away
    mottle += grain
    mottle *= deviation
    mottle += signal
    return mottle
