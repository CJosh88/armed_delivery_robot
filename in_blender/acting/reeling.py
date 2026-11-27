"""
The steps back of a man who has been pushed too hard to stay up: what the
attacker does between the push and the fall when he is thrown down a metre
from where he stood (thrown_down.py).

He is the library's recorded stumble backwards, two quick large steps with the
arms out, put on the foot he stands on as the push lands. The recorded man
stepped back of his own accord, so the push itself is laid over him: the chest
is thrown back at once and the head left behind, before hips and feet answer.
"""

from mathutils import Vector

from in_blender.acting import stepping
from in_blender.acting.bending import swung
from in_blender.acting.looking import HEAD
from in_blender.acting.stepping import LEFT
from in_blender.acting.take import Movement, on_cue
from in_blender.acting.taking_blows import Recoil
from in_blender.motion import biped
from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose
from in_blender.motion.skeleton import Skeleton

STUMBLE, STUMBLE_STANDS_ON = "reels_back", LEFT     # the clip, and the foot it keeps down through its first step
SQUARES_UP_IN = 0.55            # seconds from the push in which he goes over from how he stood into the stumble: its first step
# The push in his upper body: quick to set in, and swinging forward once as he catches himself.
JOLT = Recoil(sets_in=0.08, dies_in=0.22, swings_in=0.55)
LOWER_BACK, UPPER_BACK = "Bip01 Spine1", "Bip01 Spine2"
THROWN_BACK = {LOWER_BACK: 5.0, UPPER_BACK: 9.0}        # degrees the back is tipped the way the push goes, at its height
HEAD_LEFT_BEHIND = 9.0                                  # degrees the head nods towards the robot meanwhile


def pushed_into(actor, stood: Pose, clip: Clip, placement: Placement, pushed: float, goes: Vector,
                stays_down: biped.Leg, hard: float = 1.0) -> Movement:
    """The clip's steps at their own pace from the moment of the push, taken from how he stood, with the push laid over them."""
    steps = on_cue(clip, placement, [(pushed, 0.0), (pushed + clip.last / actor.fps, clip.last)])
    from_where_he_stood = stepping.setting_off(actor.skeleton, stood, steps, pushed, stays_down, SQUARES_UP_IN,
                                               stepping.carrying_on(actor.take))
    return lambda seconds: jolted(actor.skeleton, from_where_he_stood(seconds), seconds - pushed, goes, hard)


def jolted(skeleton: Skeleton, pose: Pose, since: float, pushed_towards: Vector, hard: float = 1.0) -> Pose:
    """The pose with what the push does to the upper body so long after it lands."""
    how_far = JOLT.at(since) * hard
    about = UP.cross(pushed_towards)
    for bone in (LOWER_BACK, UPPER_BACK):       # one at a time: the upper one hangs on the lower
        pose = swung(skeleton, pose, [(bone, about, THROWN_BACK[bone] * how_far)])
    return swung(skeleton, pose, [(HEAD, about, -HEAD_LEFT_BEHIND * how_far)])
