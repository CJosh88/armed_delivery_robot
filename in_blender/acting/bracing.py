"""
The worker bracing himself: what he does of his own accord when the bat comes
down at him. He sees it coming and curls up before it lands, the back and the
head down, the shoulders up, the elbows closing in front of his face; that
eases off once the blow is over. A blow that the robot's arm catches makes him
duck all the same, and further, since he waits for it to land.
"""

from math import exp

from in_blender.acting.bending import AHEAD, TO_THE_LEFT, UPWARDS, bent, swung
from in_blender.acting.looking import HEAD
from in_blender.motion.pose import Pose, eased
from in_blender.motion.skeleton import Skeleton

LOWER_BACK, UPPER_BACK = "Bip01 Spine1", "Bip01 Spine2"
SHOULDERS = {"L": "Bip01 L Clavicle", "R": "Bip01 R Clavicle"}
UPPER_ARMS = {"L": "Bip01 L UpperArm", "R": "Bip01 R UpperArm"}
LIFTS_ABOUT = {"L": AHEAD, "R": -AHEAD}     # the axis each shoulder turns about to come up
INWARDS = {"L": -1.0, "R": 1.0}             # the way each upper arm turns about the vertical to bring its elbow in

# Degrees, at the height of a flinch: the back curls, the head ducks, the shoulders come up, the elbows close.
FLINCH = {"lower_back": 4.0, "upper_back": 6.0, "head": 11.0, "shoulders": 9.0, "elbows": 9.0}
BRACES_FROM, EASES_OFF = 0.22, 0.3          # seconds before the bat arrives that he starts to curl up, and for it to die away
BRACED, DUCKED = 0.45, 1.1                  # how much of a flinch he is in as a blow lands, and as one is caught short of him


def tension(seconds: float, lands_at: list[float], caught_at: list[float]) -> float:
    """How much of a flinch the worker is in at that moment, for the blows that come down at him:
    those that land, and those that the robot's arm catches."""
    flinches = [BRACED * drawn_up(seconds - mark) for mark in lands_at]
    flinches += [DUCKED * drawn_up(seconds - mark) for mark in caught_at]
    return max(flinches, default=0.0)


def drawn_up(since: float) -> float:
    """From 0 to 1 as the bat comes down, and back to 0 after it."""
    if since < -BRACES_FROM:
        return 0.0
    if since < 0.0:
        return eased(1.0 + since / BRACES_FROM)
    return exp(-since / EASES_OFF)


def flinched(skeleton: Skeleton, pose: Pose, strength: float) -> Pose:
    """The pose curled up by so much of a flinch: back and head down, shoulders up, elbows in."""
    if strength <= 0.0:
        return pose
    curled = bent(skeleton, pose, [(LOWER_BACK, TO_THE_LEFT, FLINCH["lower_back"] * strength),
                                   (UPPER_BACK, TO_THE_LEFT, FLINCH["upper_back"] * strength),
                                   (HEAD, TO_THE_LEFT, FLINCH["head"] * strength),
                                   *((SHOULDERS[side], LIFTS_ABOUT[side], FLINCH["shoulders"] * strength) for side in "LR")])
    return swung(skeleton, curled, [(UPPER_ARMS[side], UPWARDS, INWARDS[side] * FLINCH["elbows"] * strength) for side in "LR"])
