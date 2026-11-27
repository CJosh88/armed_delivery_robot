"""
The attacker hit by the robot's gun (the cue "is_shot" of src/director.py): the
hit jolts him at the cue's mark, his arms drop, his legs give, and he goes down
on his back, to lie as the cue's "to" pose has him by its end. The bat leaves
his hand at the mark (attacker.py: LET_GO_AT_MARK).

The way down is the library's recorded fall on the back. In the recording the
feet slip away forwards from under the body. Here they stay where he stood and
the body is taken backwards as it drops, to where it is to lie, so that the
knees fold under him: legs that give, not feet that slip. Once he is down,
what the recording does goes over into the pose he is to lie in.

The hit itself is laid over that: a jolt, the upper body knocked the way the
shot went and wrung round at the shoulder it struck, the head left behind, and
then a moment in which he folds over the wound. Seen from where the shot came
from, the fall goes straight away from the camera; the jolt is what shows there.
"""

from math import radians

from mathutils import Quaternion, Vector

from in_blender.acting.bending import AHEAD, TO_THE_LEFT, UPWARDS, bent, swung
from in_blender.acting.looking import HEAD
from in_blender.acting.planted_feet import footing_of, stood_on
from in_blender.acting.robot_fight import ARMS
from in_blender.acting.take import Movement
from in_blender.acting.taking_blows import Recoil, share
from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose, eased, mix, with_parts
from in_blender.motion.sequence import follow_on

FALL = "knocked_down"           # the library's clip
FALLS_FROM = 4.0                # the frame of it at which the body is on its way; before it, it only starts to lean
LEGS_GIVE_AFTER = 0.12          # seconds after the hit: until then he only takes it
ARMS_DROP_IN = 0.25             # seconds from the hit in which he goes from what he was doing into the fall
# Seconds after the hit from which the fall goes over into the pose he is to lie in, as his back
# comes down on the floor, and how long that takes when the cue leaves the time: then he lies still.
COMES_TO_REST_FROM, COMES_TO_REST_IN = 0.45, 0.45
# His arms are thrown to where they will lie as he goes over, not laid there afterwards: seconds after the hit.
ARMS_FLY_FROM, ARMS_FLY_FOR = 0.28, 0.5

BAT_FLIES_CLEAR_BY = 0.45       # metres the bat's way to the floor bends out in front of him (bat_fall.py)

# The jolt: quick to set in, and swinging back once as he is already going down.
JOLT = Recoil(sets_in=0.06, dies_in=0.2, swings_in=0.45)
LOWER_BACK, UPPER_BACK = "Bip01 Spine1", "Bip01 Spine2"
# Degrees, at the height of the jolt.
KNOCKED_OVER = {LOWER_BACK: 4.0, UPPER_BACK: 7.0}       # the back tipped the way the shot went
HEAD_LEFT_BEHIND = 14.0                                 # the head nodding towards the gun as the chest goes from under it
WRUNG_ROUND = {LOWER_BACK: 5.0, UPPER_BACK: 13.0}       # his left shoulder, which the shot struck, thrown back
SHOULDER_DIPS = 6.0                                     # and down
# After the jolt he folds over the wound, until the fall throws him back: degrees forward at its most.
FOLDS_FROM, FOLDS_IN = 0.05, 0.2                        # seconds after the hit
FOLDS_OVER = {LOWER_BACK: 7.0, UPPER_BACK: 11.0, HEAD: 16.0}


def is_shot(actor, cue: dict, following: dict | None) -> None:
    """Stands as he stood up to the cue's mark, and from the hit goes down to lie as cue["to"]."""
    take = actor.take
    take.hold(cue["mark"])
    take.play(going_down(actor, cue), cue["end"], both_hands=False, looks_at=None)


def going_down(actor, cue: dict) -> Movement:
    skeleton, hit = actor.skeleton, cue["mark"]
    clip = actor.library[FALL]
    stood, lies = actor.take.poses[-1], actor.still(cue["to"])
    feet = footing_of(skeleton, stood)
    upright = follow_on(skeleton, stood, clip.pose_at(FALLS_FROM))
    down = lying_where(clip, lies, cue["to"]["yaw_degrees"])
    shot_went = level_way(Vector(cue["shot_from"]), stood.hips_position)
    comes_to_rest_in = min(COMES_TO_REST_IN, cue["end"] - hit - COMES_TO_REST_FROM)

    def movement(seconds: float) -> Pose:
        since = seconds - hit
        frame = FALLS_FROM + max(0.0, since - LEGS_GIVE_AFTER) * actor.fps
        gone = eased(share((frame - FALLS_FROM) / (clip.marks["hits_floor"] - FALLS_FROM)))
        falling = between(upright, down, gone).of(clip.pose_at(frame))
        pose = jolted(skeleton, mix(stood, falling, eased(share(since / ARMS_DROP_IN))), since, shot_went)
        pose = folded(skeleton, pose, eased(share((since - FOLDS_FROM) / FOLDS_IN)) * (1.0 - gone))
        on_his_feet = stood_on(skeleton, pose, feet)
        at_rest = mix(on_his_feet, lies, eased(share((since - COMES_TO_REST_FROM) / comes_to_rest_in)))
        arms_thrown = mix(on_his_feet, lies, eased(share((since - ARMS_FLY_FROM) / ARMS_FLY_FOR)))
        return with_parts(at_rest, arms_thrown, ARMS)
    return movement


def lying_where(clip: Clip, lies: Pose, yaw_degrees: float) -> Placement:
    """Where the fall has to be placed for it to hit the floor where he is to lie, his head the same way."""
    turn = Quaternion(UP, radians(yaw_degrees))
    landed = turn @ clip.pose_at(clip.marks["hits_floor"]).hips_position
    return Placement(turn, Vector((lies.hips_position.x - landed.x, lies.hips_position.y - landed.y, 0.0)))


def between(first: Placement, second: Placement, weight: float) -> Placement:
    return Placement(first.turn.slerp(second.turn, weight), first.move.lerp(second.move, weight))


def level_way(start: Vector, end: Vector) -> Vector:
    """Level and one long: the way from one point to another."""
    return Vector((end.x - start.x, end.y - start.y, 0.0)).normalized()


def jolted(skeleton, pose: Pose, since: float, shot_went: Vector) -> Pose:
    """The pose with what the hit does to the upper body so long after it."""
    hard = JOLT.at(since)
    about = UP.cross(shot_went)
    for bone in (LOWER_BACK, UPPER_BACK):       # one at a time: the upper one hangs on the lower
        pose = swung(skeleton, pose, [(bone, about, KNOCKED_OVER[bone] * hard)])
        pose = bent(skeleton, pose, [(bone, UPWARDS, WRUNG_ROUND[bone] * hard)])
    pose = bent(skeleton, pose, [(UPPER_BACK, AHEAD, -SHOULDER_DIPS * hard)])
    return swung(skeleton, pose, [(HEAD, about, -HEAD_LEFT_BEHIND * hard)])


def folded(skeleton, pose: Pose, how_far: float) -> Pose:
    """The pose with the back and the head bent forward: all the way at 1, not at all at 0."""
    return bent(skeleton, pose, [(bone, TO_THE_LEFT, degrees * how_far) for bone, degrees in FOLDS_OVER.items()])
