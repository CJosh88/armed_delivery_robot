"""
The gun and its mount hung on one another, joint by joint, and the one way of
putting them into a pose. A stowed gun is not rendered at all: it is out of the
camera's sight, and a robot seen from outside between two shots shows no gun.
"""

import math

import bpy

from in_blender.camera_rig import key_all
from in_blender.robot_body import gun_mount, pistol
from in_blender.robot_body.gun_pose import STOWED, GunPose
from in_blender.robot_body.measures import GUN_BOOM, GUN_PIVOT


class GunRig:
    def __init__(self, scene: bpy.types.Scene, robot_base: bpy.types.Object):
        self.bracket = gun_mount.bracket(scene, robot_base)
        self.boom = gun_mount.boom(scene, robot_base)
        self.cradle = gun_mount.cradle(scene, self.boom)
        self.gun = pistol.frame(scene, self.cradle)
        self.slide = pistol.slide(scene, self.gun)
        self.boom.location = GUN_PIVOT
        self.cradle.location = (GUN_BOOM, 0.0, 0.0)
        self.parts = [self.bracket, self.boom, self.cradle, self.gun, self.slide]

    def set(self, pose: GunPose | None) -> None:
        """Puts the gun into a pose, or stows it out of sight for None."""
        for part in self.parts:
            part.hide_render = pose is None
        for part, name, value in self.joints(pose or STOWED):
            setattr(part, name, value)

    def joints(self, pose: GunPose) -> list[tuple]:
        """What each joint is set to in a pose: (part, property, value)."""
        # Turning about a part's own y by a positive angle tips its x downwards, so lifting is negative.
        return [(self.boom, "rotation_euler", (0.0, -math.radians(pose.lift), 0.0)),
                (self.cradle, "rotation_euler", (0.0, -math.radians(pose.pitch - pose.lift), 0.0)),
                (self.gun, "rotation_euler", (0.0, 0.0, math.radians(pose.pan))),
                (self.gun, "location", (-pose.back, 0.0, 0.0)),
                (self.slide, "location", (-pose.slide, 0.0, 0.0))]

    def play(self, frames: list[float], poses: list[GunPose | None]) -> None:
        """Keys the gun's pose at each of the given frames; None is a moment at which it is stowed."""
        for part in self.parts:
            key_all(part, "hide_render", frames, [(pose is None,) for pose in poses])
        settings = [self.joints(pose or STOWED) for pose in poses]
        for joint, (part, name, _) in enumerate(settings[0]):
            key_all(part, name, frames, [at_frame[joint][2] for at_frame in settings])
