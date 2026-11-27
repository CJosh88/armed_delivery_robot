"""
A movement made to cover more or less ground with the same steps: every step
is lengthened or shortened by the same share, and the legs are bent again so
that each foot still stands where its step puts it.

For bringing a walk, a stagger or a retreat to the exact distance a scene
needs. Between about 0.6 and 1.3 times its own distance a movement still looks
like itself.
"""

from mathutils import Vector

from in_blender.motion import biped, limb_fit
from in_blender.motion.crossfade import stance_of
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton


def covering(skeleton: Skeleton, poses: list[Pose], metres: float) -> list[Pose]:
    """The poses changed so that the hips end `metres` from where they start, along the floor,
    in the direction they already go."""
    start = poses[0].hips_position
    whole = poses[-1].hips_position - start
    heads = Vector((whole.x, whole.y, 0.0))
    stretch = metres / heads.length - 1.0
    heads.normalize()
    further = lambda point: stretch * (point - start).dot(heads) * heads
    stretched = []
    for pose in poses:
        stance = stance_of(skeleton, pose)
        ankles = {leg: stance.position[leg.foot] + further(stance.position[leg.foot]) for leg in biped.LEGS}
        moved = further(pose.hips_position)
        for bone in stance.position:
            stance.position[bone] = stance.position[bone] + moved
        rotations = dict(pose.rotations)
        for leg in biped.LEGS:
            limb_fit.plant(skeleton, stance.orientation, stance.position, leg, ankles[leg])
            for bone in (leg.thigh, leg.calf):
                rotations[bone] = skeleton.rotation_of(bone, stance.orientation)
            rotations[leg.foot] = skeleton.rotation_of(leg.foot, stance.orientation)
        stretched.append(Pose(rotations, pose.hips_position + moved, pose.hips_orientation))
    return stretched
