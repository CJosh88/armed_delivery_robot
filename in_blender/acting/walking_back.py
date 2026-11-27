"""
The attacker walking back to the worker (the cue "walks" of src/director.py),
a metre at a time; and stepping back up to a robot that has shoved him off
("comes_at_robot"), which is the same walk with his eyes on the robot.

A metre from standing to standing is not a stretch of a walk: it is two or
three steps, a start and a stop. He takes the library's recorded start of a
stern walk, set on the foot he stands on, and comes to stand on guard where
the cue has him, turned to what it has him face. The bat hangs in his right
hand meanwhile, as the walker's arm has it.

He comes to stand where the beating will have him stand over the worker
(standing_over.py), so that he need not set his feet again to strike. His
guard is wide and has the left foot ahead; which of its feet is further on,
the way he walks, depends on how he has to turn as he arrives. That foot is
the one to land last, and the foot that is behind as he sets off steps first:
so it is the recorded start as it is (left, right), the same with a third step
(left, right, left), or either taken the other way round (mirror.py).

He seldom arrives facing the way he walked: the worker is to one side of his
way. So the steps set out straight for the spot the other foot will stand on,
and through the last of them he turns on that foot to face what he is to face,
which brings the last foot down ahead of him and his hips over his place. The
recorded man walked on; he stops, the last step running out as he comes over
his front foot.

He sets off in time to be standing by the cue's end, which is a little before
the cue starts: the shout that comes before a walk leaves him the time
(shouting.py).
"""

from math import pi, radians

from mathutils import Quaternion, Vector

from in_blender.acting import mirror, on_guard, standing_over, stepping
from in_blender.acting.on_guard import ARMS, ball_of, feet_of
from in_blender.acting.stepping import ARRIVES_AT, LEFT, RIGHT, heading_of, level
from in_blender.acting.take import Movement
from in_blender.acting.taking_blows import share
from in_blender.motion import biped
from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose, eased

TWO_STEPS, THREE_STEPS = "stride_in", "stride_three"   # both begin with the left foot, standing on the right
TURNS_FROM = "pivots"           # their mark from which the foot he turns on is down: the one that stays down through the last step
TURNS_AT_MOST = radians(60.0)   # as far as he turns on it; what is left he turns as he takes up his guard
# Seconds before the cue's end at which his last step lands, left for taking up his guard, and the frames that takes.
STANDS_BY, TAKES_GUARD_OVER = 0.5, 10
STOPS_WITHIN = 0.12             # metres short of his place at which the last step lands: he comes on that far as he stops
RUNS_OUT_IN = 0.1               # seconds' worth of the walk that he still makes once the last step is down
SHORTEST, LONGEST = 0.5, 1.8    # metres the steps are made to cover at least and at most, whatever the way asks


def sets_off_at(actor, cue: dict) -> float:
    """The moment he sets off, to be where the cue has him by its end."""
    stood, stance = actor.take.poses[-1], on_guard.as_placed(actor, stands_at(actor, cue))
    stride, _ = strides(actor, stood, level(stance.hips_position), lands_last(actor, stood, stance))
    return cue["end"] - STANDS_BY - stride.marks[ARRIVES_AT] / actor.fps


def stands_at(actor, cue: dict) -> Placement:
    """Where the stance is placed once he has arrived: where the beating has it, over the worker's
    guard as it is at the cue's end."""
    return standing_over.placed(cue["to"], actor.guard_at(cue["end"]))


def lands_last(actor, stood: Pose, stance: Pose) -> biped.Leg:
    """The foot to land last as he walks from how he stands to a stance: the one it has further on, that way."""
    goes = level(stance.hips_position) - level(stood.hips_position)
    return LEFT if stepping.is_behind(actor.skeleton, stance, goes, RIGHT) else RIGHT


def strides(actor, stood: Pose, place: Vector, ends_on: biped.Leg) -> tuple[Clip, biped.Leg]:
    """The steps that take him to a place from how he stands, ending on that foot, and the foot
    they keep down through the first of them. The foot that is behind steps first: two steps end
    on the other foot, three on the same one."""
    left_first = stepping.is_behind(actor.skeleton, stood, place - level(stood.hips_position), LEFT)
    clip = actor.library[THREE_STEPS if left_first == (ends_on is LEFT) else TWO_STEPS]
    if left_first:
        return clip, RIGHT
    # Taken the other way round, the steps keep the arms of the recording: the right one is the one that carries the bat low.
    return mirror.the_other_way_round(actor.skeleton, clip, but_for=ARMS), LEFT


def walks(actor, cue: dict, following: dict | None, looks_at=None) -> None:
    """Walks to where the cue has him, his eyes on the worker's head unless he is to look elsewhere."""
    take, looks_at = actor.take, looks_at or actor.worker_head
    on_guard.wait(actor, cue["from"], sets_off_at(actor, cue))
    stood, sets_off = take.poses[-1], take.seconds
    stands = stands_at(actor, cue)
    stance, facing = on_guard.as_placed(actor, stands), stands.turn
    stops_at = level(stance.hips_position) - facing @ Vector((STOPS_WITHIN, 0.0, 0.0))
    ends_on = lands_last(actor, stood, stance)
    stride, stands_on = strides(actor, stood, stops_at, ends_on)
    arrives = sets_off + stride.marks[ARRIVES_AT] / actor.fps
    feet = (stands_on, stepping.other_foot(ends_on))
    walking = stepping.coming_to_rest(turning_in(actor, stride, stood, feet, stops_at, facing, sets_off), arrives, RUNS_OUT_IN)
    walking = stepping.setting_off(actor.skeleton, stood, walking, sets_off, stands_on, was_doing=stepping.carrying_on(take))
    take.play(walking, arrives, both_hands=False, looks_at=looks_at)
    # Set off late, he still stops as a man stops: what follows waits the moment that takes.
    stands_until = max(on_guard.until_what_follows(actor, cue, following), arrives + STANDS_BY)
    on_guard.stand(actor, cue["to"], stands_until, looks_at=looks_at, placed=stands, over=TAKES_GUARD_OVER)


def turning_in(actor, clip: Clip, stood: Pose, feet: tuple[biped.Leg, biped.Leg], stops_at: Vector, facing: Quaternion,
               sets_off: float) -> Movement:
    """The steps from the moment he sets off, on the foot he stands on, made to bring his hips over
    a spot as the last of them lands, heading the way he is to face by then: straight to where the
    foot he turns on comes down, and round on it through the last step. `feet` are those two: the
    one he stands on, and the one that stays down through the last step. How long the steps have to
    be and which way they set out depend on each other, so they are worked out three times."""
    skeleton, fps = actor.skeleton, actor.fps
    stands_on, turns_on_foot = feet
    turns_from, lands = clip.marks[TURNS_FROM], clip.marks[ARRIVES_AT]
    his_foot = level(ball_of(skeleton, stands_on, feet_of(skeleton, stood)[stands_on]))
    metres, heads_at_last = (stops_at - level(stood.hips_position)).length, facing
    for _ in range(3):
        steps = stepping.reaching(skeleton, clip, metres)
        on_foot = level(ball_of(skeleton, stands_on, feet_of(skeleton, steps.poses[0])[stands_on]))
        turns_on = level(ball_of(skeleton, turns_on_foot, feet_of(skeleton, steps.poses[turns_from])[turns_on_foot]))
        hips = level(steps.poses[lands].hips_position)
        heads = heading_of(hips - level(steps.poses[0].hips_position))
        comes_down_at = stops_at - Quaternion(UP, heading_of(heads_at_last @ Vector((1.0, 0.0, 0.0))) - heads) @ (hips - turns_on)
        sets_out = Quaternion(UP, heading_of(comes_down_at - his_foot) - heading_of(turns_on - on_foot))
        turns = wrapped(heading_of(facing @ Vector((1.0, 0.0, 0.0))) - heads - sets_out.to_euler().z)
        turns = max(-TURNS_AT_MOST, min(TURNS_AT_MOST, turns))
        heads_at_last = Quaternion(UP, turns + heads + sets_out.to_euler().z)
        metres = min(max(metres * (comes_down_at - his_foot).length / (turns_on - on_foot).length, SHORTEST), LONGEST)
    placement = Placement(sets_out, his_foot - sets_out @ on_foot)
    foot_stands_at = sets_out @ turns_on + placement.move

    def movement(seconds: float) -> Pose:
        frame = (seconds - sets_off) * fps
        turned = turns * eased(share((frame - turns_from) / (lands - turns_from)))
        round_the_foot = Placement(Quaternion(UP, turned), foot_stands_at - Quaternion(UP, turned) @ foot_stands_at)
        return round_the_foot.of(placement.of(steps.pose_at(frame)))
    return movement


def wrapped(angle: float) -> float:
    """The angle between minus and plus half a turn."""
    return (angle + pi) % (2 * pi) - pi
