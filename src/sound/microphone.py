"""
The robot's microphone: the small capsule of a body camera and the recorder
behind it. It turns the sound that arrives into the sound that is kept.

Sound comes in on the capsule's own scale: 1 is the loudest it takes without
distorting, which for such a capsule is about 120 decibels of sound pressure
(OVERLOADS_AT). On the way to the file:

    the capsule   hears little below 150 hertz and little above 7 kilohertz,
                  hisses a little, and flattens whatever is louder than it takes
    the gain      a recorder turns quiet scenes up and loud ones down by itself.
                  It turns down at once and up again slowly, so that after a
                  gunshot everything else is gone for a moment and comes back
    the file      nothing can be louder than the file's full scale

That is what makes a shot on such a recording sound as it does: a flattened
crack, the room's roar held up by the gain as it recovers, and the room coming
back after it. The band and the times are those of small recorders in general,
not of one camera's data sheet.
"""

import numpy as np

from sound.signals import amplitude, between, samples_in, shaped

OVERLOADS_AT = 120.0            # decibels of sound pressure at which the capsule starts to flatten the sound
HEARS_FROM, HEARS_TO = 150.0, 7000.0        # hertz
HISS = amplitude(30.0 - OVERLOADS_AT)       # the capsule's own noise, as loud as a very quiet room
AIMS_AT = amplitude(-8.0)       # the height, against the file's full scale, the gain brings loud sound to
MOST_GAIN = amplitude(36.0)     # how far it turns a quiet scene up
TURNS_DOWN_IN = 0.008           # seconds in which the gain has mostly followed a sudden loud noise
TURNS_UP_BY = 15.0              # decibels a second by which it comes back afterwards
LISTENS_EVERY = 0.002           # seconds: the gain is set anew this often


def recorded(arriving: np.ndarray) -> np.ndarray:
    """The sound track as the microphone records it, from the sound that arrives at it."""
    heard = shaped(arriving, between(HEARS_FROM, HEARS_TO))
    heard += HISS * np.random.default_rng(seed=0).standard_normal(len(heard)).astype(np.float32)
    flattened = np.tanh(heard)
    return np.clip(flattened * automatic_gain(flattened), -1.0, 1.0).astype(np.float32)


def automatic_gain(sound: np.ndarray) -> np.ndarray:
    """The factor the recorder scales each sample by: as much as brings the loudest of the moment to
    AIMS_AT, never more than MOST_GAIN, turned down quickly and up slowly."""
    block = samples_in(LISTENS_EVERY)
    whole_blocks = sound[:len(sound) // block * block].reshape(-1, block)
    loudest = np.abs(whole_blocks).max(axis=1)
    wanted = np.minimum(MOST_GAIN, AIMS_AT / np.maximum(loudest, 1e-9))
    follows_down = 1.0 - np.exp(-LISTENS_EVERY / TURNS_DOWN_IN)
    up_a_block = amplitude(TURNS_UP_BY * LISTENS_EVERY)
    gains, gain = np.empty(len(wanted)), MOST_GAIN
    for number, target in enumerate(wanted):
        gain = gain + follows_down * (target - gain) if target < gain else min(target, gain * up_a_block)
        gains[number] = gain
    middles = (np.arange(len(gains)) + 0.5) * block
    return np.interp(np.arange(len(sound)), middles, gains).astype(np.float32)
