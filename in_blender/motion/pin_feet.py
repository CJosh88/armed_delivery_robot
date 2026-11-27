"""
Planted feet held still.

A foot that stands on the floor does not quite stand still once a recording is
on a character: the recorded foot wanders a centimetre or two by itself, and it
is not shaped like the character's, so the same ankle pushing off puts the ball
of a longer foot somewhere else. Over a walk that shows as feet skating.

So after a clip is baked, every stretch in which the ball of a foot is on the
floor is found, the ball is held at the middle of where it was over that
stretch, and the leg is bent again to suit. Before and after the stretch the
foot eases out of and into its place over a few frames. A foot that is on the
floor but really moving (dragged, shuffled) is left alone.

A clip that repeats is handled as it will be played: going round, travelling.
"""

from mathutils import Vector

from in_blender.motion import biped, limb_fit, measure
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

EASES_OVER = 3              # frames before and after a plant
REALLY_MOVING = 0.10        # metres: a foot that goes further than this while on the floor is not standing
ROUNDS = 3                  # a repeating clip is laid out so many times; the middle round is the one kept


def pinned(skeleton: Skeleton, poses: list[Pose], travel: Vector | None = None) -> list[Pose]:
    """The poses with every planted foot held where it stands. `travel` is given for a clip that
    repeats: what it covers per round, which its poses do not contain."""
    if travel is None:
        return hold(skeleton, poses)
    last = len(poses) - 1
    at = lambda frame: Pose(poses[frame % last].rotations, poses[frame % last].hips_position + travel * (frame / last),
                            poses[frame % last].hips_orientation)
    held = hold(skeleton, [at(frame) for frame in range(ROUNDS * last + 1)])[last:2 * last + 1]
    in_place = [Pose(pose.rotations, pose.hips_position - travel * (1.0 + frame / last), pose.hips_orientation)
                for frame, pose in enumerate(held)]
    return in_place[:-1] + [in_place[0]]


def hold(skeleton: Skeleton, poses: list[Pose]) -> list[Pose]:
    frames = measure.frames_of(skeleton, poses)
    held = list(poses)
    for leg in biped.LEGS:
        for frame, shift in shifts(skeleton, frames, leg).items():
            orientation, position = frames[frame]
            limb_fit.plant(skeleton, orientation, position, leg, position[leg.foot] + shift)
            again = {bone: skeleton.rotation_of(bone, orientation) for bone in (leg.thigh, leg.calf, leg.foot)}
            held[frame] = held[frame].with_rotations(again)
    return held


def shifts(skeleton: Skeleton, frames: list[measure.Frame], leg: biped.Leg) -> dict[int, Vector]:
    """For the frames in and around this foot's plants, how far along the floor the foot has to
    be moved to stand where the plant has it."""
    found: dict[int, tuple[float, Vector]] = {}         # frame -> (how firmly it is held, the shift)
    for plant in measure.plants(frames, leg.toes, skeleton.head[leg.toes].z):
        balls = [level(frames[frame][1][leg.toes]) for frame in plant]
        if max((a - b).length for a in balls for b in balls) > REALLY_MOVING:
            continue
        middle = sum(balls, Vector()) / len(balls)
        for frame, ball in zip(plant, balls):
            found[frame] = (1.0, middle - ball)
        for step in range(1, EASES_OVER + 1):
            firmness = 1.0 - step / (EASES_OVER + 1)
            for frame, at_end in ((plant.start - step, balls[0]), (plant.stop - 1 + step, balls[-1])):
                if 0 <= frame < len(frames) and found.get(frame, (0.0,))[0] < firmness:
                    found[frame] = (firmness, (middle - at_end) * firmness)
    return {frame: shift for frame, (_, shift) in found.items()}


def level(point: Vector) -> Vector:
    return Vector((point.x, point.y, 0.0))
