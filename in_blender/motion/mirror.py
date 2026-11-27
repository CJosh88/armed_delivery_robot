"""
A recording as its mirror image, left and right changed over: for a movement
recorded on the other hand than the character needs it on. The man of
bat_ready threatens with his right side to the other; the attacker, who
strikes from his right shoulder, stands with his left side to the worker.

numpy only.
"""

import numpy as np

from in_blender.motion.source_clip import SourceClip

SIDES = (("Left", "Right"), ("LHip", "RHip"), ("LThumb", "RThumb"))     # how the joints of the two sides are named
LEFT_TO_RIGHT = np.diag([1.0, -1.0, 1.0])       # a clip heads along +X and has its left along +Y


def other_side(joint: str) -> str:
    """The name of the same joint on the other side of the body; a joint of the middle keeps its own."""
    for left, right in SIDES:
        if joint.startswith(left):
            return right + joint[len(left):]
        if joint.startswith(right):
            return left + joint[len(right):]
    return joint


def mirror(clip: SourceClip) -> None:
    """Changes a clip that has been stood (source_clip.stand) into its mirror image in the upright
    plane through its heading: each joint takes the place and the turn of the one on the other
    side, as a mirror shows them."""
    others = [clip.joint(other_side(name)) for name in clip.joints]
    clip.positions = clip.positions[:, others] @ LEFT_TO_RIGHT
    clip.turns = LEFT_TO_RIGHT @ clip.turns[:, others] @ LEFT_TO_RIGHT
    clip.zero_pose_positions = clip.zero_pose_positions[others] @ LEFT_TO_RIGHT
    clip.travel = clip.travel @ LEFT_TO_RIGHT
