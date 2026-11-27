"""
The robot's gun as the rest of the scene deals with it: drawn or stowed in a
still, and acted out over a shot.

    pistol.py, gun_mount.py     the gun and the mount's parts
    gun_rig.py                  the parts hung on one another, joint by joint
    gun_pose.py                 a pose as joint settings, and the pose that aims at a point
    gun_acts.py                 what the mount does in each clip of a shot
    muzzle_flash.py             the one frame in which it fires
    gun_smoke.py, gun_gas.py    what hangs in the air afterwards, and how fire and smoke are drawn

The gun is built the first time it is needed. A session in which the robot has
no gun therefore has nothing of it in the scene, and renders as it always did.
"""

import math

import bpy

from in_blender.camera_rig import KEYS_PER_FRAME
from in_blender.robot_body import gun_smoke
from in_blender.robot_body.gun_acts import aims_of, pose_at
from in_blender.robot_body.gun_pose import aimed_at, muzzle_of
from in_blender.robot_body.gun_rig import GunRig
from in_blender.robot_body.muzzle_flash import MuzzleFlash


class Gun:
    def __init__(self, scene: bpy.types.Scene, robot_base: bpy.types.Object):
        self.scene, self.robot_base = scene, robot_base
        self.rig = self.flash = self.smoke = None

    def build(self) -> None:
        if self.rig is None:
            self.rig = GunRig(self.scene, self.robot_base)
            self.flash = MuzzleFlash(self.scene, self.rig.gun)
            self.smoke = gun_smoke.Smoke(self.scene, self.robot_base)

    def show(self, state: dict) -> None:
        """Up and aimed straight ahead when state["robot"]["gun_drawn"] is true, as it is in the
        still after a shot; stowed out of sight otherwise. No flash and no smoke: the shot is over."""
        drawn = state["robot"].get("gun_drawn", False)
        if drawn:
            self.build()
        if self.rig:
            self.rig.set(aimed_at(None) if drawn else None)

    def play(self, shot: dict, clock) -> None:
        """The "gun" track of the shot as keyframes. The gun is keyed several times a frame, as the
        camera is, because its kick is quicker than the frames follow each other. Each shot's flash is
        on the first frame at or after its mark, so that a video of any frame rate has it in one frame."""
        if not shot["gun"]:
            return
        self.build()
        aims = aims_of(shot)
        keys = [key / KEYS_PER_FRAME for key in range((clock.frames_in(shot["seconds"]) + 1) * KEYS_PER_FRAME + 1)]
        self.rig.play(keys, [pose_at(clock.seconds_at(key), aims) for key in keys])
        for number, (clip, aim) in enumerate(aims):
            fired_on = math.ceil(clock.frame_at(clip["mark"]) - 1e-6)
            # Keyed only from the frame before the shot until the smoke is gone: outside that, both stay hidden.
            for frame in range(fired_on - 1, fired_on + math.ceil(gun_smoke.LASTS * clock.fps) + 1):
                self.flash.show(number if frame == fired_on else None)
                self.smoke.show((frame - fired_on) / clock.fps, *muzzle_of(aim))
                self.flash.key(frame)
                self.smoke.key(frame)
