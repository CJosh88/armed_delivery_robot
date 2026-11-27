"""
The robot's own body: a wheeled base with a mast that carries the camera, the
arm that reaches into the camera's view when the robot blocks, pushes or grips,
and, on a robot that has one, the gun it draws to fire.

Nothing of it shows in the robot's own camera while the arm is at rest, but it
is all there as real parts, so it casts its shadow and is seen from outside.
Only the gun is not: it is built when first drawn, and rendered only while it is out.

    measures.py                 the sizes every file here agrees on
    shapes.py, materials.py     how a part is made, and what of
    chassis.py, wheels.py       the base and its two driven wheels
    mast.py                     what stands on the base: mast, head, the bracket for the arm
    arm_shells.py, gripper.py   the arm's parts
    arm_rig.py                  the parts hung on one another, joint by joint
    arm_pose.py                 a pose as joint angles, and the angles that reach a point
    arm_acts.py, arm_track.py   what the arm's motors are told to do in each clip of a shot
    arm_springs.py              how the arm lags, runs on and gives on its joints
    arm_motion.py               the two together: the arm's pose at every frame
    gun.py                      the gun on its mount; the files it is made of are listed there
"""

import bpy

from in_blender.robot_body import chassis, mast
from in_blender.robot_body.arm_acts import script_of, standing_pose
from in_blender.robot_body.arm_motion import poses_of
from in_blender.robot_body.arm_rig import ArmRig
from in_blender.robot_body.gun import Gun
from in_blender.robot_body.wheels import Wheels


class RobotBody:
    def __init__(self, scene: bpy.types.Scene, robot_base: bpy.types.Object):
        chassis.build(scene, robot_base)
        mast.build(scene, robot_base)
        self.wheels = Wheels(scene, robot_base)
        self.arm = ArmRig(scene, robot_base)
        self.gun = Gun(scene, robot_base)

    def show(self, state: dict) -> None:
        """The arm folded away, or gripping the attacker's arm when state["robot"]["gripping"] is true;
        the gun up when state["robot"]["gun_drawn"] is."""
        self.arm.set(standing_pose(state))
        self.gun.show(state)

    def play(self, shot: dict, clock) -> None:
        """The "arm" track of the shot acted out as keyframes, one on every frame, the wheels turning,
        and the "gun" track."""
        self.wheels.play(shot, clock)
        frames = clock.frames_in(shot["seconds"])
        for number, pose in enumerate(poses_of(script_of(shot), clock.fps, frames)):
            self.arm.set(pose)
            self.arm.key(number + 1)
        self.gun.play(shot, clock)
