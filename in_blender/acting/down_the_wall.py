"""
Going down against a wall (the graffiti scenario). Shot from behind at the
wall he was spraying, he falls onto it and slides down it onto his knees. Shot
or thrown back against a wall behind him, he slides down it until he sits.

There is no recording of either. Both are made of poses by hand, a fresh one
on every frame, as far gone as he is at that moment through the two parts of
the way: onto the wall, and down it (people/poses_at_wall.py). So his feet,
his knees and whatever of him is on the wall stay where they are. He falls
onto the wall ever faster and is stopped by it at once; he starts down it
slowly, held up by it, and comes to rest.

What hit him is laid over that as it is over the brawl's attacker: the shot's
jolt (shot_down.py), or the shove (shoved.py).
"""

from mathutils import Vector

from in_blender.acting import on_guard, shot_down, shoved, stills
from in_blender.acting.take import Movement
from in_blender.acting.taking_blows import share
from in_blender.motion.pose import Placement, Pose, eased, mix
from in_blender.people import poses_at_wall, posing

# Seconds after the hit or the shove: when his body meets the wall, when he starts down it, and when he is down.
MEETS_WALL_AT, STARTS_DOWN_AT, IS_DOWN_BY = 0.38, 0.47, 1.3
SLOW_TO_START = 1.25            # above 1, the slide begins slower and is at its quickest later
GOES_OVER_IN = 0.22             # seconds in which he goes over from how he stood into the way down
THROWN_HARD = 1.6               # how much harder than a shove he keeps his feet under the one that sends him down bends him
HAND_WAS_AT = 1.45              # metres above the floor at which his hand was on the wall, if no state says


def ends_at_a_wall(cue: dict) -> bool:
    return bool(cue["to"]) and cue["to"]["pose"] in ("fallen_onto_wall", "slumped_against_wall")


def is_shot(actor, cue: dict, following: dict | None) -> None:
    """Stands as he stood up to the cue's mark, and from the hit goes down against the wall, to be as cue["to"]."""
    take, skeleton = actor.take, actor.skeleton
    take.hold(cue["mark"])
    shot_went = shot_down.level_way(Vector(cue["shot_from"]), take.poses[-1].hips_position)
    jolt = lambda pose, since: shot_down.jolted(skeleton, pose, since, shot_went)
    take.play(going_down(actor, cue, jolt), cue["end"], both_hands=False, looks_at=None)


def is_thrown_down(actor, cue: dict, following: dict | None) -> None:
    """Squares up to the arm as it comes, and from the shove at the cue's mark goes down against the wall behind him."""
    take, skeleton = actor.take, actor.skeleton
    on_guard.turn_on_robot(actor, cue["from"], cue["mark"])
    shove = lambda pose, since: shoved.jolted(skeleton, pose, since, THROWN_HARD)
    take.play(going_down(actor, cue, shove), cue["end"], both_hands=False, looks_at=None)


def going_down(actor, cue: dict, laid_over) -> Movement:
    """The way down from the pose the take has got to, begun at the cue's mark. laid_over(pose,
    seconds since) gives the pose with what hit him."""
    began, lies = cue["mark"], cue["to"]
    stood = actor.take.poses[-1]
    there = Placement.at(lies["position"], lies["yaw_degrees"])
    hand_was_at = cue["from"]["sprays_at"][2] if "sprays_at" in cue["from"] else HAND_WAS_AT

    def movement(seconds: float) -> Pose:
        since = seconds - began
        by_hand = posing.Pose(actor.character.skeleton)
        if lies["pose"] == "fallen_onto_wall":
            poses_at_wall.falling_onto_wall(by_hand, onto_wall(since), down_wall(since), hand_was_at)
        else:
            poses_at_wall.sliding_down_wall(by_hand, onto_wall(since), down_wall(since))
        going = there.of(stills.as_motion_pose(actor.skeleton, by_hand))
        return laid_over(mix(stood, going, eased(share(since / GOES_OVER_IN))), since)
    return movement


def onto_wall(since: float) -> float:
    """How far he has fallen onto the wall: ever faster, until it stops him."""
    return share(since / MEETS_WALL_AT) ** 2


def down_wall(since: float) -> float:
    """How far he has slid down it."""
    return eased(share((since - STARTS_DOWN_AT) / (IS_DOWN_BY - STARTS_DOWN_AT)) ** SLOW_TO_START)
