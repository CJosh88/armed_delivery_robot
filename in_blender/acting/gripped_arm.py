"""
The right forearm in the robot's gripper: the arm bent again so that the
forearm, a little above the wrist, is where the jaws are, whatever the body is
doing. If that is out of the arm's reach the body is drawn after it, the feet
staying where they stand.
"""

from mathutils import Vector

from in_blender.motion import biped, limb_fit
from in_blender.motion.pose import Pose
from in_blender.motion.skeleton import Skeleton

RIGHT_ARM = biped.ARMS[1]
LIMB = (RIGHT_ARM.upper, RIGHT_ARM.forearm, RIGHT_ARM.hand)
GRIPPED_ABOVE_WRIST = 0.06      # metres up the forearm from the wrist: where the jaws close
REACHES_TO = 0.97               # of the arm's full length: further than this the body is drawn after the arm
FITTING_ROUNDS = 2              # the forearm's direction changes as the arm is bent, and with it where the wrist has to be


def grip_on(skeleton: Skeleton, pose: Pose, jaws: Vector, share: float = 1.0) -> Pose:
    """The pose with the right forearm in the gripper's jaws; with a share below 1 the arm goes
    only part of the way there."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    hips = pose.hips_position + drawn_after(position, jaws) * share
    if hips != pose.hips_position:
        ankles = {leg: position[leg.foot].copy() for leg in biped.LEGS}
        position = skeleton.positions(orientation, hips)
        for leg in biped.LEGS:
            limb_fit.plant(skeleton, orientation, position, leg, ankles[leg])
    for _ in range(FITTING_ROUNDS):
        along_forearm = (position[RIGHT_ARM.hand] - position[RIGHT_ARM.forearm]).normalized()
        wrist = position[RIGHT_ARM.hand].lerp(jaws + along_forearm * GRIPPED_ABOVE_WRIST, share)
        limb_fit.reach(orientation, position, LIMB, wrist, bend_towards=position[RIGHT_ARM.forearm] - position[RIGHT_ARM.upper])
    limb_fit.bend_about_own_hinge(skeleton, orientation, position, LIMB)
    limb_fit.roll_forearm_with_hand(skeleton, orientation, position, RIGHT_ARM)
    bent_again = [bone for leg in biped.LEGS for bone in (leg.thigh, leg.calf, leg.foot)] + [*LIMB, RIGHT_ARM.twist]
    return Pose({**pose.rotations, **{bone: skeleton.rotation_of(bone, orientation) for bone in bent_again}},
                hips, pose.hips_orientation)


def drawn_after(position: dict[str, Vector], jaws: Vector) -> Vector:
    """How far along the floor the body has to follow for the jaws to be within the right arm's reach."""
    shoulder, elbow, wrist = (position[bone] for bone in LIMB)
    reach = ((elbow - shoulder).length + (wrist - elbow).length - GRIPPED_ABOVE_WRIST) * REACHES_TO
    to_jaws = jaws - shoulder
    if to_jaws.length <= reach:
        return Vector((0.0, 0.0, 0.0))
    return Vector((to_jaws.x, to_jaws.y, 0.0)).normalized() * (to_jaws.length - reach)
