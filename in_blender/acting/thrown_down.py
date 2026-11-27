"""
The attacker thrown down by the robot's hard shove: the reaction
"is_thrown_down" of src/director.py.

Thrown a metre back, he first makes the one step of the recorded stumble that
a man makes who is going over (reeling.py), and from where it lands he is the
library's recorded fall on the back, at its own pace. As it drops, the fall is
taken to where the cue has him lying, the way shot_down.py takes its fall;
once he is down, what the recording does goes over into the pose he is to lie
in. Thrown down where he stands, there is no step. The bat leaves his hand as
the push lands (attacker.py: LET_GO_AT_MARK).
"""

from in_blender.acting import on_guard, reeling, stepping
from in_blender.acting.shot_down import between, lying_where
from in_blender.acting.stepping import level
from in_blender.acting.take import Movement
from in_blender.acting.taking_blows import share
from in_blender.motion.pose import Pose, eased, mix
from in_blender.motion.sequence import follow_on

FALL = "knocked_down"
HARD = 1.6                      # how much harder than a shove he keeps his feet under this one bends him
STEPS_BACK_FIRST_FROM = 0.8     # metres he is thrown: from this on he makes a step of the stumble before he falls
FALLS_AFTER = 0.5               # seconds after the push at which that step has landed and the fall begins
GOES_OVER_IN = 0.25             # seconds in which he goes over from what he was doing into the fall
# Seconds after the fall begins from which it goes over into the pose he is to lie in, and how long that takes.
COMES_TO_REST_FROM, COMES_TO_REST_IN = 0.75, 0.6


def is_thrown_down(actor, cue: dict, following: dict | None) -> None:
    """Stands as he stood up to the cue's mark, and from the push goes down to lie as cue["to"]."""
    take, pushed = actor.take, cue["mark"]
    on_guard.turn_on_robot(actor, cue["from"], pushed)
    stood, lies = take.poses[-1], actor.still(cue["to"])
    thrown = level(lies.hips_position) - level(stood.hips_position)
    falls_at = pushed
    if thrown.length >= STEPS_BACK_FIRST_FROM:
        falls_at = pushed + FALLS_AFTER
        stumble, stands_on = stepping.leading_off(actor.skeleton, actor.library[reeling.STUMBLE], stood, thrown,
                                                  reeling.STUMBLE_STANDS_ON)
        stumble, placement = stepping.taking_him_to(actor.skeleton, stumble, stood, level(lies.hips_position), stands_on)
        stumbling = reeling.pushed_into(actor, stood, stumble, placement, pushed, thrown.normalized(), stands_on, HARD)
        take.play(stumbling, falls_at, both_hands=False, looks_at=actor.around.camera)
    take.play(falling(actor, lies, cue["to"]["yaw_degrees"], falls_at), cue["end"], both_hands=False, looks_at=None)


def falling(actor, lies: Pose, yaw_degrees: float, since: float) -> Movement:
    """The fall from the pose the take has got to, begun at the moment `since`, to lying as `lies`."""
    skeleton, clip = actor.skeleton, actor.library[FALL]
    was, was_doing = actor.take.poses[-1], stepping.carrying_on(actor.take)
    upright = follow_on(skeleton, was, clip.poses[0])
    down = lying_where(clip, lies, yaw_degrees)

    def movement(seconds: float) -> Pose:
        fallen_for = seconds - since
        frame = max(0.0, fallen_for) * actor.fps
        gone = eased(share(frame / clip.marks["hits_floor"]))
        falls = between(upright, down, gone).of(clip.pose_at(frame))
        if fallen_for < GOES_OVER_IN:           # what he was doing carries him on as he goes over: he does not stop to fall
            falls = on_guard.part_way_into(skeleton, was, was_doing(seconds), falls, eased(share(fallen_for / GOES_OVER_IN)), 0.0)
        return mix(falls, lies, eased(share((fallen_for - COMES_TO_REST_FROM) / COMES_TO_REST_IN)))
    return movement
