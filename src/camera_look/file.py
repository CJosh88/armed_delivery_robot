"""
The last step: the file. A camera does not keep the picture its chip made but a
compressed copy of it, and the compression leaves marks of its own.

A still goes through JPEG and back. A video is encoded the way body cameras
record: H.264 High profile at a fixed bitrate (the data sheets of the Axon
Body 2, the Motorola V300 and the Axis W102), with a keyframe every second and
no B-frames, as a recorder's simple encoder would do it (an assumption).
"""

import io

import numpy as np
from PIL import Image

# An Axon Body 2 spends 6 Mbit/s on 1280 x 720 at 30 frames a second. For as many pixels as
# 1024 x 576 has, at our 24 frames a second, that is 3 Mbit/s.
BITS_PER_SECOND_PER_PIXEL = 3_000_000 / (1024 * 576)
# ffmpeg's ordinary way from RGB to video colour and back leaves the picture a grey level darker. This way is exact.
EXACT_COLOUR = "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int+bicubic"
COLOUR_LABELS = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                 "-color_trc", "bt709", "-color_range", "tv"]


def through_jpeg(picture: np.ndarray, quality: int) -> np.ndarray:
    """The picture as it comes back out of a JPEG file with colour at half size, as cameras write them."""
    file = io.BytesIO()
    Image.fromarray(picture).save(file, format="JPEG", quality=quality, subsampling="4:2:0")
    return np.asarray(Image.open(file).convert("RGB"))


def h264(width: int, height: int, fps: int) -> list[str]:
    """What ffmpeg has to be told to encode frames of this size as a body camera's recorder would."""
    bitrate = str(round(BITS_PER_SECOND_PER_PIXEL * width * height))
    return ["-vf", EXACT_COLOUR, "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-bf", "0",
            "-g", str(fps), "-keyint_min", str(fps), "-sc_threshold", "0",
            "-b:v", bitrate, "-maxrate", bitrate, "-bufsize", bitrate, *COLOUR_LABELS, "-movflags", "+faststart"]
