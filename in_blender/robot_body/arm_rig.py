"""
The arm's moving parts hung on one another, joint by joint, and the one way of
putting them into a pose. Each part is its own joint: it turns about its own
origin, and the next part is fixed to it further along.
"""

import math

import bpy

from in_blender.robot_body import arm_shells, cables, gripper
from in_blender.robot_body.arm_pose import Pose
from in_blender.robot_body.measures import FOREARM, HAND, SHOULDER, UPPER_ARM

# Where the people part pins an arm that the gripper holds: the middle of the closed jaws.
HOLD_POINT_NAME = "gripper_hold"
HOLD_POINT = (HAND, 0.0, 0.0)           # in the hand's own frame: along the hand from the wrist's axis


class ArmRig:
    def __init__(self, scene: bpy.types.Scene, robot_base: bpy.types.Object):
        self.turret = arm_shells.turret(scene, robot_base)
        self.upper_arm = arm_shells.upper_arm(scene, self.turret)
        self.forearm = arm_shells.forearm(scene, self.upper_arm)
        self.hand = gripper.hand(scene, self.forearm)
        self.left_jaw, self.right_jaw = (gripper.jaw(scene, self.hand, side) for side in (1.0, -1.0))
        self.turret.location = SHOULDER
        self.forearm.location = (UPPER_ARM, 0.0, 0.0)
        self.hand.location = (FOREARM, 0.0, 0.0)
        cables.build(scene, self.forearm, self.hand)
        self.hold = bpy.data.objects.new(HOLD_POINT_NAME, None)
        scene.collection.objects.link(self.hold)
        self.hold.parent, self.hold.location = self.hand, HOLD_POINT

    def set(self, pose: Pose) -> None:
        self.turret.rotation_euler.z = math.radians(pose.yaw)
        # Turning about a part's own y by a positive angle tips its x downwards, so bending up is negative.
        for part, bend in ((self.upper_arm, pose.shoulder), (self.forearm, pose.elbow), (self.hand, pose.wrist)):
            part.rotation_euler.y = -math.radians(bend)
        self.left_jaw.location.y, self.right_jaw.location.y = pose.jaws / 2, -pose.jaws / 2

    def key(self, frame: int) -> None:
        """Records the pose the arm is in as the pose of that frame."""
        self.turret.keyframe_insert("rotation_euler", index=2, frame=frame)
        for part in (self.upper_arm, self.forearm, self.hand):
            part.keyframe_insert("rotation_euler", index=1, frame=frame)
        for jaw in (self.left_jaw, self.right_jaw):
            jaw.keyframe_insert("location", index=1, frame=frame)
