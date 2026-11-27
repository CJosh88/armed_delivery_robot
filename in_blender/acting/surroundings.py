"""
What the actors need to know of the scene around them while a shot is acted
out: where the robot and its camera are at any moment, where its gripper is,
when the gripper holds the attacker's arm, and what the session recorded step
by step.

The gripper is read off the robot's arm as it has been keyed, so the robot's
body has to have played the shot before the actors do (stage.py has it so).
"""

import math

import bpy
from mathutils import Matrix, Vector

from in_blender.camera_rig import CAMERA_HEIGHT
from in_blender.robot_body.arm_acts import GRAB_POINT, script_of
from in_blender.robot_body.arm_rig import HOLD_POINT_NAME
from in_blender.robot_motion import DrivePath


class Surroundings:
    def __init__(self, scene: bpy.types.Scene, shot: dict, clock):
        self.scene, self.clock = scene, clock
        self.drive = DrivePath(shot["start"]["robot"], shot["robot"])
        self.holds = script_of(shot).holds          # (from, until) in seconds: the gripper holds the attacker's arm
        self.seconds = shot["seconds"]
        self.steps = shot["steps"]                  # the recorded steps, each with the time it takes in the shot

    def of_robot(self, seconds: float, point: tuple[float, float, float]) -> Vector:
        """A point given in the robot's own frame (x ahead, y left, z up), as a point of the scene at that moment."""
        position, yaw_degrees, _ = self.drive.at(seconds)
        turned = Matrix.Rotation(math.radians(yaw_degrees), 4, "Z")
        return Matrix.Translation((position[0], position[1], 0.0)) @ turned @ Vector(point)

    def camera(self, seconds: float) -> Vector:
        return self.of_robot(seconds, (0.0, 0.0, CAMERA_HEIGHT))

    def grab_point(self, seconds: float) -> Vector:
        """Where the robot's gripper closes when it grabs."""
        return self.of_robot(seconds, GRAB_POINT)

    def gripper(self, seconds: float) -> tuple[Vector, Vector]:
        """Where the middle of the closed jaws is at that moment, and the wrist of the robot's hand behind them."""
        hold = bpy.data.objects.get(HOLD_POINT_NAME)
        if hold is None:                            # a stage without the robot's body
            return self.grab_point(seconds), self.grab_point(seconds)
        frame = self.clock.frame_at(seconds)
        self.scene.frame_set(int(frame), subframe=frame - int(frame))
        return hold.matrix_world.translation.copy(), hold.parent.matrix_world.translation.copy()

    def held_until(self, seconds: float) -> float | None:
        """When the hold that is on at that moment ends; None if the gripper holds nobody then."""
        return next((until for since, until in self.holds if since <= seconds < until), None)

    def let_go_before(self, seconds: float) -> float | None:
        """When the gripper last opened before that moment; None if it had held nobody."""
        return max((until for since, until in self.holds if until <= seconds), default=None)
