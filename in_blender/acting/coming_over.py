"""
Coming over from what the take is doing into another movement with a step of
each foot: how the attacker gets into his stance against the robot, into a
swing and back out of it.

The take's own fade (motion/crossfade.py) tells whether a foot stands by how
high the ball of the foot is, and a foot it takes to be in the air it mixes
with the body, wherever that carries it. The stance against the robot has one
foot up on its ball and the swings end with the other so, and there that foot
wandered and sank. Here every foot is told what to do: it stays where the old
movement has it, steps once, the one with further to go first, and then is
where the new movement has it. A stepping foot leaves the floor before it
travels and is back down as it arrives.
"""

from math import pi, sin

from in_blender.acting.take import Movement, Take
from in_blender.motion import biped, limb_fit
from in_blender.motion.crossfade import Stance, Step, stance_of
from in_blender.motion.pose import Pose, eased, mix
from in_blender.motion.skeleton import Skeleton

LIFT_PER_METRE, HIGHEST_LIFT = 0.35, 0.07       # how high a foot is lifted for a step of a given length, and at the most
SAME_PLACE_WITHIN = 0.03        # metres: a foot this near to where it is going shifts there through the whole fade
IN_THE_AIR_FROM = 0.05          # metres the ball of a foot is above where it rests: that foot is in a step of its own


def coming_over(take: Take, arriving: Movement, frames: int) -> Movement:
    """The movement that goes over, during so many frames from where the take has got to, from
    what the take is doing into another movement, and then is that movement."""
    first, fps = len(take.poses), take.fps
    leaving = [take.sequence.carry_on(step) for step in range(1, frames + 1)]
    faded = stepped_over(take.skeleton, leaving, [arriving((first + step) / fps) for step in range(frames)])
    return lambda seconds: faded[round(seconds * fps) - first] if round(seconds * fps) - first < frames else arriving(seconds)


def stepped_over(skeleton: Skeleton, leaving: list[Pose], arriving: list[Pose]) -> list[Pose]:
    """The poses of a fade from how one movement would carry on into another over the same
    frames, the body mixed and each foot taking one step."""
    frames = len(arriving)
    old = [stance_of(skeleton, pose) for pose in leaving]
    new = [stance_of(skeleton, pose) for pose in arriving]
    steps = steps_of(skeleton, old, new)
    return [with_feet_stepping(skeleton, mix(leaving[frame], arriving[frame], eased((frame + 1) / (frames + 1))),
                               old[frame], new[frame], steps, frame) for frame in range(frames)]


def steps_of(skeleton: Skeleton, old: list[Stance], new: list[Stance]) -> dict[biped.Leg, Step]:
    """When each foot goes over to the new movement. A foot the new movement has in the air, or
    one that has hardly anywhere to go, takes the whole fade; two that have to step share it,
    the one with further to go first."""
    frames = len(new)
    apart = {leg: (new[-1].position[leg.foot] - old[0].position[leg.foot]).length for leg in biped.LEGS}
    lifted = {leg: new[-1].position[leg.toes].z > skeleton.head[leg.toes].z + IN_THE_AIR_FROM for leg in biped.LEGS}
    has_to_step = [leg for leg in biped.LEGS if apart[leg] > SAME_PLACE_WITHIN and not lifted[leg]]
    in_turn = sorted(has_to_step, key=lambda leg: -apart[leg])
    share = frames // max(len(in_turn), 1)
    steps = {}
    for leg in biped.LEGS:
        first = in_turn.index(leg) * share if leg in in_turn else 0
        last = first + share - 1 if leg in in_turn else frames - 1
        steps[leg] = Step(first, last, min(HIGHEST_LIFT, LIFT_PER_METRE * apart[leg]) if leg in in_turn else 0.0)
    return steps


def with_feet_stepping(skeleton: Skeleton, pose: Pose, old: Stance, new: Stance,
                       steps: dict[biped.Leg, Step], frame: int) -> Pose:
    """A mixed pose with each foot put where its own step has it, and its leg bent to suit."""
    now = stance_of(skeleton, pose)
    rotations = dict(pose.rotations)
    for leg, step in steps.items():
        lifted = step.weight(frame)
        carried = eased(lifted)
        ankle = old.position[leg.foot].lerp(new.position[leg.foot], carried)
        ankle.z += step.lift * sin(pi * lifted)
        for bone in (leg.foot, leg.toes):
            was, will_be = old.orientation[bone].to_quaternion(), new.orientation[bone].to_quaternion()
            now.orientation[bone] = was.slerp(will_be, carried).to_matrix()
        limb_fit.plant(skeleton, now.orientation, now.position, leg, ankle)
        for bone in (leg.thigh, leg.calf, leg.foot, leg.toes):
            rotations[bone] = skeleton.rotation_of(bone, now.orientation)
    return Pose(rotations, pose.hips_position, pose.hips_orientation)
