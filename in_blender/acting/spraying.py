"""
The man with the spray can in a replay (the graffiti scenario): his cue
"sprays", acted with the poses made by hand for it (people/poses_spraying.py),
a fresh one on every frame, so that his can follows the strokes of the piece.

What the robot's arm and gun do to him he takes as the brawl's attacker takes
it, with the library's recorded movement (attacker.py): shoved, thrown down,
caught, shot, leaving. Only what happens while he goes on spraying is here. A
push he stands and a grab he twists out of are laid over his spraying, as they
are over the attacker's stance (arm_reactions.py).
"""

from mathutils import Vector

from in_blender.acting import arm_reactions, stills
from in_blender.motion.pose import Placement, Pose, eased, mix
from in_blender.people import poses
from in_blender.people.around import Around, frame_of

ROLE = "attacker"               # the avatar that plays him (src/graffiti_state.py)


def as_he_sprays(actor, person: dict, seconds: float) -> Pose:
    """A spraying man of a scene state as a pose of the motion library, where he is in the scene:
    his can at the spot the state names, the robot where it is at that moment of the shot."""
    into_own_frame = frame_of(person["position"], person["yaw_degrees"]).inverted()
    around = Around(robot_camera=into_own_frame @ actor.around.camera(seconds), gripper=None,
                    sprays_at=into_own_frame @ Vector(person["sprays_at"]))
    by_hand = poses.pose_for(ROLE, person["pose"], actor.character.skeleton, around)
    return Placement.at(person["position"], person["yaw_degrees"]).of(stills.as_motion_pose(actor.skeleton, by_hand))


def sprays(actor, cue: dict, following: dict | None) -> None:
    """The can goes from where the cue's "from" has it to where its "to" has it, and he with it.
    A cue with "pushed_at" or "grabbed_at" has the robot's arm reach him at that moment."""
    spraying = lambda seconds: part_way(actor, cue, seconds)
    if "pushed_at" in cue:
        spraying = arm_reactions.pushed(actor.skeleton, spraying, cue["pushed_at"],
                                        away_from_robot(actor, cue, "pushed_at"))
    if "grabbed_at" in cue:
        spraying = arm_reactions.reared_back(actor.skeleton, spraying, cue["grabbed_at"],
                                             away_from_robot(actor, cue, "grabbed_at"))
    actor.take.play(spraying, cue["end"], both_hands=False, looks_at=None)


def part_way(actor, cue: dict, seconds: float) -> Pose:
    """His pose at a moment of the cue. Where its two ends name different poses, as when he looks
    round at the robot, he goes over from the one into the other."""
    was, will_be = cue["from"], cue["to"]
    gone = min(1.0, max(0.0, (seconds - cue["start"]) / (cue["end"] - cue["start"])))
    can_at = Vector(was["sprays_at"]).lerp(Vector(will_be["sprays_at"]), gone)
    pose = as_he_sprays(actor, {**will_be, "sprays_at": can_at}, seconds)
    if was["pose"] == will_be["pose"]:
        return pose
    return mix(as_he_sprays(actor, {**was, "sprays_at": can_at}, seconds), pose, eased(gone))


def away_from_robot(actor, cue: dict, at: str) -> Vector:
    """The level way from the robot to him at the moment the cue names: the way its arm pushes him."""
    robot = actor.around.of_robot(cue[at], (0.0, 0.0, 0.0))
    stands = cue["to"]["position"]
    return Vector((stands[0] - robot.x, stands[1] - robot.y, 0.0)).normalized()
