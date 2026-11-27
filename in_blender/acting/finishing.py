"""
What is laid over the attacker's poses once his whole take is there: fists,
breath, where he looks, both hands on the bat, and the forearm in the robot's
gripper for as long as it holds him.

The order matters. A breath lifts the shoulders apart and a fade mixes two
grips, so the two fists are put back on one handle after both; the gripped
forearm is fitted last of all, to where the jaws are on that very frame.
"""

from math import sin

from mathutils import Vector

from in_blender.acting.bending import AHEAD, TO_THE_LEFT, bent
from in_blender.acting.gripped_arm import grip_on
from in_blender.acting.looking import looking_at
from in_blender.acting.take import Take
from in_blender.motion import grip
from in_blender.motion.breathing import Breath, breathing
from in_blender.motion.pose import Pose
from in_blender.motion.two_hands import TwoHandedGrip

OUT_OF_BREATH = Breath(per_minute=32.0, depth=2.2)
LOWER_BACK, SWAYS_DEGREES = "Bip01 Spine1", 0.7
HAND_AT_EASE = 0.3              # how far a hand that holds nothing is closed
HEAD_FOLLOWS = 0.8              # how far the head turns to what he looks at; the recorded head does the rest
TAKES_HOLD_OVER, LOOKS_OVER = 3, 5      # frames over which a hand comes to the bat, and the head to what he looks at
HAND_OPENS_IN = 4               # frames after the bat is let go
JAWS_CLOSE_OVER, JAWS_OPEN_OVER = 2, 3  # frames over which the forearm comes into the gripper before it shuts, and leaves it after


def finished(actor, take: Take, bat_held_until: float) -> list[Pose]:
    """The take's poses, one per frame, with all of the above. The right hand is a fist round the
    bat up to the moment bat_held_until (attacker.py)."""
    skeleton, fps = take.skeleton, take.fps
    both_hands = take.share_of("both_hands", TAKES_HOLD_OVER)
    looks = take.share_of("looks_at", LOOKS_OVER)
    looked_at = last_named(take, "looks_at")
    in_jaws = gripped(actor.around, len(take.poses), fps)
    two_handed = TwoHandedGrip(skeleton)
    poses = []
    for frame, pose in enumerate(take.poses):
        seconds = frame / fps
        pose = pose.with_rotations(fists(skeleton, both_hands[frame], (seconds - bat_held_until) * fps))
        pose = bent(skeleton, breathing(skeleton, pose, seconds, OUT_OF_BREATH), swaying(seconds))
        if looks[frame] > 0.0 and looked_at[frame]:
            pose = looking_at(skeleton, pose, looked_at[frame](seconds), HEAD_FOLLOWS * looks[frame])
        if both_hands[frame] > 0.0:
            pose = two_handed.holding(pose, both_hands[frame])
        if in_jaws[frame]:
            share, jaws = in_jaws[frame]
            pose = grip_on(skeleton, pose, jaws, share)
        poses.append(pose)
    return poses


def swaying(seconds: float) -> list:
    """A slow, uneven shifting of the upper body, so that he is never quite still even where a
    movement is held: turns for bending.bent."""
    return [(LOWER_BACK, TO_THE_LEFT, SWAYS_DEGREES * (sin(2.9 * seconds) + 0.6 * sin(4.7 * seconds + 1.3))),
            (LOWER_BACK, AHEAD, 0.7 * SWAYS_DEGREES * sin(2.1 * seconds + 0.5))]


def fists(skeleton, both_hands: float, frames_since_let_go: float) -> dict:
    """The fingers of a frame: the right fist round the bat until it is let go, the left one when it holds the bat too."""
    holds = min(1.0, max(0.0, 1.0 - frames_since_let_go / HAND_OPENS_IN))
    right = HAND_AT_EASE + (1.0 - HAND_AT_EASE) * holds
    left = HAND_AT_EASE + (1.0 - HAND_AT_EASE) * both_hands * holds
    return {**grip.closed_hand(skeleton, "R", right), **grip.closed_hand(skeleton, "L", left)}


def last_named(take: Take, what: str) -> list:
    """For every pose, what the take names there or, where it names nothing, named last before:
    what a head still turns to while it is turning away."""
    named, last = [], None
    for doing in take.doing:
        last = doing.get(what) or last
        named.append(last)
    return named


def gripped(around, frames: int, fps: int) -> list[tuple[float, Vector] | None]:
    """For every frame, how far the forearm is in the gripper and where the jaws are: wholly in
    them while they hold, coming to where they will shut just before, leaving where they opened just after."""
    found = [None] * frames
    for since, until in around.holds:
        first, last = round(since * fps), min(round(until * fps), frames - 1)
        for frame in range(max(first - JAWS_CLOSE_OVER, 0), min(last + JAWS_OPEN_OVER, frames - 1) + 1):
            held_at = min(max(frame, first), last)
            share = 1.0 - max(first - frame, 0) / JAWS_CLOSE_OVER - max(frame - last, 0) / JAWS_OPEN_OVER
            if share > 0.0:
                found[frame] = (share, around.gripper(held_at / fps)[0])
    return found
