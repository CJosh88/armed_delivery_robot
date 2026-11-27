"""
The bat in both of his hands through a movement of the fight with the robot,
and out of his own head and neck.

Going over from one hold of the bat to another mixes the arms joint by joint.
Half way between two holds that each keep clear of the head the bat can lie
right through it; and where he comes from holding it in one hand, the two
fists are far apart, and closing them on the handle half way between them
(finishing.py) would carry the bat off to where neither hold has it. A
recording made with an axe by someone with shorter arms does the same on its
own. So here the bat stays in the right fist. That fist is kept out of his
head, the bat is turned about it, the shortest way, wherever its line comes
too near the middle of his head or of his neck, and the left fist is put on
its handle, both arms bent again to suit. The head is taken as it will be once
finishing.py has turned it to what he looks at.
"""

from math import asin

from mathutils import Matrix, Vector

from in_blender.acting.finishing import HEAD_FOLLOWS
from in_blender.acting.looking import looking_at
from in_blender.acting.take import Movement
from in_blender.motion import limb_fit
from in_blender.motion.pose import UP, Pose
from in_blender.motion.skeleton import Skeleton
from in_blender.motion.two_hands import FISTS_APART, TwoHandedGrip

# What the bat's axis keeps clear of: (bone, metres ahead of and above where the bone begins, metres clear at the least).
HEAD = ("Bip01 Head", 0.02, 0.09, 0.15)         # the middle of the head, a hand's breadth above the top of the neck
NECK = ("Bip01 Neck", 0.0, 0.0, 0.11)
FIST_CLEARS_HEAD_BY = 0.16      # metres from the middle of the head to the middle of the fist, at the least


def held(skeleton: Skeleton, grip: TwoHandedGrip, movement: Movement, looks_at,
         fist_clears_head_by: float = FIST_CLEARS_HEAD_BY) -> Movement:
    """A movement with the bat in both fists and out of his head on every frame. looks_at gives
    the point he looks at for a moment of the shot."""
    return lambda seconds: in_both_hands(skeleton, grip, movement(seconds), looks_at(seconds), fist_clears_head_by)


def in_both_hands(skeleton: Skeleton, grip: TwoHandedGrip, pose: Pose, looked_at: Vector,
                  fist_clears_head_by: float = FIST_CLEARS_HEAD_BY) -> Pose:
    """The pose with the right fist and the bat clear of his head and neck if they are not, and
    the left fist on the handle that the right fist holds. His head is where it will be when he
    looks at that point."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    held_at, recorded = grip.fist("R", orientation, position)
    looking = skeleton.orientations(looking_at(skeleton, pose, looked_at, HEAD_FOLLOWS))
    middle_of = lambda bone, ahead, above: position[bone] + skeleton.turn_of(bone, looking) @ (skeleton.ahead * ahead + UP * above)
    from_head = held_at - middle_of(*HEAD[:3])
    fist = held_at + from_head.normalized() * max(0.0, fist_clears_head_by - from_head.length)
    points = recorded
    for bone, ahead, above, clears_by in (HEAD, NECK):
        points = turned_clear(points, middle_of(bone, ahead, above) - fist, clears_by)
    if points != recorded or fist != held_at:
        grip.put("R", orientation, position, fist, points, 1.0)
    grip.put("L", orientation, position, fist + points * FISTS_APART, points, 1.0)
    again = {}
    for arm in grip.arms.values():
        limb_fit.roll_forearm_with_hand(skeleton, orientation, position, arm)
        again.update({bone: skeleton.rotation_of(bone, orientation) for bone in (arm.upper, arm.forearm, arm.twist, arm.hand)})
    return pose.with_rotations(again)


def turned_clear(points: Vector, to_middle: Vector, clears_by: float) -> Vector:
    """The way a bat points out of a fist, turned no further than it takes for its line to pass
    so far from a point: the nearer that point is to the fist, the further the bat has to point away from it."""
    far_enough = asin(min(1.0, clears_by / to_middle.length))
    turns_about = to_middle.cross(points)
    if points.angle(to_middle) >= far_enough or turns_about.length < 1e-6:
        return points
    return Matrix.Rotation(far_enough - points.angle(to_middle), 3, turns_about) @ points
