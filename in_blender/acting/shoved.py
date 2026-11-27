"""
The attacker shoved by the robot's arm and staying on his feet: the reactions
"staggers_back" and "staggers" of src/director.py.

He is a man with a bat in a fight, and is shoved as one: both fists stay on
the bat at his shoulder and his eyes on the robot. Shoved a metre back, he is
the library's shoved_back, a boxer giving ground: his weight goes back over
his feet, the front foot and then the rear one step back, quick and wide, and
he sits down low into the last step to catch himself. Its steps are made to
end where the cue has him afterwards (giving_ground.py). With no room behind
him, a wall or a stack of crates at his back, he is the end of the same
retreat (shoved_step): his front foot is drawn back a short step and he sinks
low over both. Either way he comes up out of it into his guard (on_guard.py).

He has seen the arm coming: by the time it reaches him he has squared up to
the robot where he stands, so the push is in his chest.

The boxer gave ground of his own accord. So the push itself is laid over him,
as it is over a man who holds his ground (arm_reactions.py): his chest is
thrown back at once and his head left behind, before his hips and his feet
have answered.
"""

from mathutils import Vector

from in_blender.acting import arm_reactions, mirror, on_guard, stepping
from in_blender.acting.bending import TO_THE_LEFT, bent
from in_blender.acting.giving_ground import GivingGround
from in_blender.acting.looking import HEAD
from in_blender.acting.on_guard import ARMS
from in_blender.acting.stepping import RIGHT, level
from in_blender.acting.take import Movement
from in_blender.motion.library import Clip
from in_blender.motion.pose import Pose, eased, with_parts
from in_blender.motion.skeleton import Skeleton

RETREAT, CATCH = "shoved_back", "shoved_step"       # both end as he is at his lowest
REAR_FOOT = RIGHT               # the foot that is behind as both clips begin
# Of the pace it was recorded at: a shove is quicker than a boxer's retreat, and one who cannot go back is longer in sinking.
PACE = {RETREAT: 1.15, CATCH: 0.85}
# Seconds after the push at which the clip begins. The retreat begins with his weight going back
# over feet that stand; the catch begins with a foot coming down, which his chest has to be ahead of.
FEET_ANSWER_AFTER = {RETREAT: 0.0, CATCH: 0.08}
GOES_OVER_IN = 0.25             # seconds from the push in which his body goes over from how he stood into the clip
COMES_BACK = 0.1                # metres short of his place at which the last step lands: his body carries on that far
# The push in his back: how far it bends each bone of it backwards (degrees), less than in one who
# holds his ground, since he goes with it; and how far his head nods meanwhile.
BENT_BACK, HEAD_LEFT_BEHIND = 5.0, 7.0
NOT_MOVED = Vector()            # his hips are not knocked back besides: the clips take them back
HARDER_WITH_NO_ROOM = 1.4       # how much more of that he takes when he cannot go with it


def staggers_back(actor, cue: dict, following: dict | None) -> None:
    """Pushed at the cue's mark, he gives ground to where the cue has him afterwards and is on guard there."""
    on_guard.turn_on_robot(actor, cue["from"], cue["mark"])
    stood, place = actor.take.poses[-1], on_guard.hips_at(cue["to"])
    away = (place - level(stood.hips_position)).normalized()
    retreat = as_he_stands(actor.skeleton, actor.library[RETREAT], stood, away)
    ground = GivingGround(actor.skeleton, retreat, stood, to_robot(actor, stood, cue["mark"]), place - away * COMES_BACK)
    be_shoved(actor, cue, ground)
    on_guard.stand(actor, cue["to"], on_guard.until_what_follows(actor, cue, following), looks_at=actor.around.camera, at_his_place=True)


def staggers(actor, cue: dict, following: dict | None) -> None:
    """Pushed at the cue's mark with no room behind him: one short step catches him, low, and he is on guard again where he stood."""
    on_guard.turn_on_robot(actor, cue["from"], cue["mark"])
    stood = actor.take.poses[-1]
    faces = to_robot(actor, stood, cue["mark"])
    catch = as_he_stands(actor.skeleton, actor.library[CATCH], stood, -faces)
    be_shoved(actor, cue, GivingGround(actor.skeleton, catch, stood, faces), HARDER_WITH_NO_ROOM)
    on_guard.stand(actor, cue["to"], on_guard.until_what_follows(actor, cue, following), looks_at=actor.around.camera,
                   hips=level(stood.hips_position))


def to_robot(actor, stood: Pose, seconds: float) -> Vector:
    """The level way from where he stands to the robot at that moment, one long."""
    return level(actor.around.of_robot(seconds, (0.0, 0.0, 0.0)) - stood.hips_position).normalized()


def as_he_stands(skeleton: Skeleton, clip: Clip, stood: Pose, away: Vector) -> Clip:
    """The clip as someone takes it who stands as he does: the other way round if his rear foot is the other one."""
    return mirror.the_other_way_round(skeleton, clip) if stepping.is_behind(skeleton, stood, away, REAR_FOOT) else clip


def be_shoved(actor, cue: dict, ground: GivingGround, hard: float = 1.0) -> None:
    """Has him take the clip from the push to its end, where he has caught himself: his fists on the bat, his eyes on the robot."""
    name = ground.clip.name
    caught = cue["mark"] + FEET_ANSWER_AFTER[name] + ground.clip.last / (actor.fps * PACE[name])
    shoved = pushed_into(actor, ground, cue["mark"], hard)
    actor.take.play(shoved, caught, both_hands=cue["from"].get("holds") == "bat", looks_at=actor.around.camera)


def pushed_into(actor, ground: GivingGround, pushed: float, hard: float) -> Movement:
    """The clip at its pace from the moment of the push, taken from what he was doing, with the
    push laid over it. His arms stay as he held them: the boxer's fists are down at first, a punch
    coming back, and the bat is not to leave his shoulder."""
    name, was_doing = ground.clip.name, stepping.carrying_on(actor.take)

    def movement(seconds: float) -> Pose:
        since, stands = seconds - pushed, was_doing(seconds)
        frame = max(0.0, since - FEET_ANSWER_AFTER[name]) * actor.fps * PACE[name]
        gone_over = eased(min(1.0, max(0.0, since / GOES_OVER_IN)))
        gives_ground = with_parts(ground.at(frame, stands, gone_over), stands, ARMS)
        return jolted(actor.skeleton, gives_ground, since, hard)
    return movement


def jolted(skeleton: Skeleton, pose: Pose, since: float, hard: float) -> Pose:
    """The pose with what the push does to his back and head so long after it lands. The feet stay where the pose has them."""
    knocked = arm_reactions.recoil(since) * hard
    leant = arm_reactions.leaning(skeleton, pose, NOT_MOVED, BENT_BACK, knocked)
    return bent(skeleton, leant, [(HEAD, TO_THE_LEFT, HEAD_LEFT_BEHIND * knocked)])
