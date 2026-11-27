"""
Going over from one movement into another during a few frames, without the
feet gliding.

Mixing two poses mixes where their feet are, so when the two movements stand
differently, a plain cross-fade drags both feet across the floor. Here the
body is mixed as usual, but a foot that stands on the floor in either movement
changes over on its own, as one small step: it stays where the old movement has
it, is lifted, and comes down where the new movement has it. Two feet that
stand both before and after take their steps one after the other, so that one
of them is always on the floor. The legs are bent again to suit (limb_fit.py).
A foot that is in the air in both movements is simply mixed with the body.

All poses are in one space, that of the scene's floor (pose.Placement).
"""

from dataclasses import dataclass
from math import pi, sin

from mathutils import Matrix, Vector

from in_blender.motion import biped, limb_fit
from in_blender.motion.pose import Pose, eased, mix
from in_blender.motion.skeleton import Skeleton

ON_THE_FLOOR_WITHIN = 0.02      # metres above its height at rest: the ball of a foot this low stands
SAME_PLACE_WITHIN = 0.02        # metres: a foot this near to where it should be is mixed, not stepped
LIFT_PER_METRE, HIGHEST_LIFT = 0.3, 0.05
SHORTEST_FADE_WITH_STEPS = 4    # frames


@dataclass
class Stance:
    """Where a pose has its bones: every bone's orientation, and where each begins."""
    orientation: dict[str, Matrix]
    position: dict[str, Vector]


@dataclass
class Step:
    """One foot's own change-over within a fade: from frame `first` to frame `last`, lifted so high in between."""
    first: int
    last: int
    lift: float

    def weight(self, frame: int) -> float:
        """How far the foot has gone over to the new movement: 0 before its step, 1 after."""
        return eased(min(1.0, max(0.0, (frame - self.first + 1) / (self.last - self.first + 1))))


def stance_of(skeleton: Skeleton, pose: Pose) -> Stance:
    orientation = skeleton.orientations(pose)
    return Stance(orientation, skeleton.positions(orientation, pose.hips_position))


def cross_fade(skeleton: Skeleton, leaving: list[Pose], arriving: list[Pose], hold_feet: bool = True) -> list[Pose]:
    """The poses of a fade: `leaving` is how the old movement would carry on, frame by frame, and
    `arriving` the new movement over the same frames. The fade begins nearly all old and ends nearly all new."""
    frames = len(arriving)
    old = [stance_of(skeleton, pose) for pose in leaving]
    new = [stance_of(skeleton, pose) for pose in arriving]
    steps = steps_for(skeleton, old, new) if hold_feet and frames >= SHORTEST_FADE_WITH_STEPS else {}
    faded = []
    for frame in range(frames):
        pose = mix(leaving[frame], arriving[frame], eased((frame + 1) / (frames + 1)))
        faded.append(with_stepping_feet(skeleton, pose, old[frame], new[frame], steps, frame) if steps else pose)
    return faded


def steps_for(skeleton: Skeleton, old: list[Stance], new: list[Stance]) -> dict[biped.Leg, Step]:
    """The step each foot takes: none for a foot that is in the air in both movements or stands
    in the same place in both. Feet that stand in both share the fade out between them, one after
    the other; a foot that stands in one only has the whole fade to leave or reach its place."""
    frames = len(new)
    stood = {leg: is_on_the_floor(skeleton, old[0], leg) for leg in biped.LEGS}
    will_stand = {leg: is_on_the_floor(skeleton, new[-1], leg) for leg in biped.LEGS}
    apart = {leg: (new[-1].position[leg.foot] - old[0].position[leg.foot]).length for leg in biped.LEGS}
    moving = [leg for leg in biped.LEGS if (stood[leg] or will_stand[leg]) and apart[leg] > SAME_PLACE_WITHIN]
    # Of two feet that stand before and after, the one that carries less of the body goes first:
    # the one further from under the hips.
    under_hips = old[0].position[skeleton.hips]
    in_turn = sorted((leg for leg in moving if stood[leg] and will_stand[leg]),
                     key=lambda leg: -level_distance(old[0].position[leg.foot], under_hips))
    share = frames // max(len(in_turn), 1)
    steps = {}
    for leg in moving:
        first = in_turn.index(leg) * share if leg in in_turn else 0
        last = first + share - 1 if leg in in_turn else frames - 1
        steps[leg] = Step(first, last, min(HIGHEST_LIFT, LIFT_PER_METRE * apart[leg]))
    return steps


def is_on_the_floor(skeleton: Skeleton, stance: Stance, leg: biped.Leg) -> bool:
    return stance.position[leg.toes].z < skeleton.head[leg.toes].z + ON_THE_FLOOR_WITHIN


def level_distance(first: Vector, second: Vector) -> float:
    return (Vector((first.x, first.y)) - Vector((second.x, second.y))).length


def with_stepping_feet(skeleton: Skeleton, pose: Pose, old: Stance, new: Stance,
                       steps: dict[biped.Leg, Step], frame: int) -> Pose:
    """The mixed pose with each stepping foot put where its own step has it, and its leg bent to suit."""
    now = stance_of(skeleton, pose)
    rotations = dict(pose.rotations)
    for leg, step in steps.items():
        weight = step.weight(frame)
        ankle = old.position[leg.foot].lerp(new.position[leg.foot], weight)
        ankle.z += step.lift * sin(pi * weight)
        for bone in (leg.foot, leg.toes):
            was, will_be = old.orientation[bone].to_quaternion(), new.orientation[bone].to_quaternion()
            now.orientation[bone] = was.slerp(will_be, weight).to_matrix()
        limb_fit.plant(skeleton, now.orientation, now.position, leg, ankle)
        for bone in (leg.thigh, leg.calf, leg.foot, leg.toes):
            rotations[bone] = skeleton.rotation_of(bone, now.orientation)
    return Pose(rotations, pose.hips_position, pose.hips_orientation)
