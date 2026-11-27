"""
How strongly each fault of a body-worn camera shows in the robot's pictures.

    "medium"   the robot's camera. What costs small writing its legibility is the lens's softness,
               the smoothing and the file's quality. With these values a text-reading model read
               a 0.8 m door sign through this lens from 6 metres every time, and from 8 metres
               only just; with softness 0.5, smoothing 0.008 and JPEG 62 it failed at 6 metres
    "plain"    no faults at all, only the exposure and a plain tone curve: for looking at the
               scene itself while it is being built

Lengths are in pixels of a frame 1024 wide and grow with the frame.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Look:
    # The lens (lens.py).
    glare: tuple = ()                        # glow round every bright spot: (radius in pixels, share of the light) per ring
    glare_tint: tuple = (1.0, 0.96, 1.06)    # the glow's red, green and blue
    smear: tuple = (0.0, 0.0, 0.0)           # a greasy lens cover's sideways streak: share of the light, length, thickness
    dirt: float = 0.0                        # how patchy the glow is, 0 to 1
    fringe_pixels: float = 0.0               # how far red and blue lie apart from green in the frame's corners
    vignette_stops: float = 0.0              # light lost in the frame's corners
    soft_pixels: float = 0.0                 # blur of the lens itself
    soft_corners: float = 0.0                # share of the fine detail the lens loses towards the corners
    # The sensor (exposure.py, sensor.py).
    white_balance: tuple = (1.0, 1.0, 1.0)   # the tint that automatic white balance leaves behind
    noise: float = 0.0                       # 1 is an ideal sensor of this size, 2 has twice its grain
    mottle: float = 0.6                      # coarse coloured blotches, as a share of the fine grain
    # The chip (chip.py).
    shadow_lift: float = 0.0                 # how much dark regions are brightened ("wide dynamic range"), 0 to 0.5
    knee: float = 1.0                        # the signal at which highlights start to flatten; at 1 they clip hard
    contrast: float = 0.0
    saturation: float = 1.0
    smoothing: float = 0.0                   # detail weaker than this, with white as 1, is wiped out along with the noise
    sharpening: float = 0.0
    sharpening_pixels: float = 1.0
    # The file (file.py).
    jpeg_quality: int | None = None          # of a still; None leaves it uncompressed


LOOKS = {
    "medium": Look(glare=((2.0, 0.035), (8.0, 0.025), (40.0, 0.02), (200.0, 0.015)), smear=(0.004, 150.0, 1.5), dirt=0.5,
                   fringe_pixels=1.0, vignette_stops=0.7, soft_pixels=0.3, soft_corners=0.5,
                   white_balance=(1.02, 1.0, 0.95), noise=2.0, shadow_lift=0.25, knee=0.8, contrast=0.2,
                   saturation=1.08, smoothing=0.004, sharpening=0.9, sharpening_pixels=1.2, jpeg_quality=75),
    "plain": Look(),
}
