"""
The two driven wheels. Each is a part of its own, so that in a replay it turns
as the robot drives, and the two turn opposite ways as the robot turns on the
spot.
"""

import math

import bmesh
import bpy

from in_blender.robot_body.materials import ALUMINIUM, PLASTIC, RUBBER
from in_blender.robot_body.measures import WHEEL_ASIDE, WHEEL_RADIUS, WHEEL_WIDTH
from in_blender.robot_body.shapes import ALONG_Y, at, finish, screws_in_a_circle, sideways, turned
from in_blender.robot_motion import DrivePath


class Wheels:
    def __init__(self, scene: bpy.types.Scene, robot_base: bpy.types.Object):
        self.wheels = {side: wheel(scene, robot_base, side) for side in (1.0, -1.0)}       # left, right

    def play(self, shot: dict, clock) -> None:
        """Rolls each wheel over the ground it covers in the shot's drives and turns, frame by frame."""
        drive = DrivePath(shot["start"]["robot"], shot["robot"])
        position, yaw, _ = drive.at(0.0)
        for frame in range(1, clock.frames_in(shot["seconds"]) + 1):
            new_position, new_yaw, _ = drive.at((frame - 1) / clock.fps)
            heading = math.radians(yaw)
            ahead = (new_position[0] - position[0]) * math.cos(heading) + (new_position[1] - position[1]) * math.sin(heading)
            swung = math.radians(new_yaw - yaw)
            for side, part in self.wheels.items():
                # Turning to the left takes the left wheel backwards and the right one forwards.
                part.rotation_euler.y += (ahead - side * swung * WHEEL_ASIDE) / WHEEL_RADIUS
                part.keyframe_insert("rotation_euler", index=1, frame=frame)
            position, yaw = new_position, new_yaw


def wheel(scene: bpy.types.Scene, parent: bpy.types.Object, side: float) -> bpy.types.Object:
    """The wheel on the left (side 1) or the right (side -1): a rubber tyre on an aluminium rim,
    with the hub cap and its ring of screws on the outer face."""
    bm = bmesh.new()
    half, tread = WHEEL_WIDTH / 2, WHEEL_RADIUS
    turned(bm, ALONG_Y, [(-half, tread - 0.03), (-half, tread - 0.008), (-half + 0.007, tread), (half - 0.007, tread),
                         (half, tread - 0.008), (half, tread - 0.03)], RUBBER)
    turned(bm, ALONG_Y, [(-half + 0.004, tread - 0.028), (half - 0.004, tread - 0.028)], ALUMINIUM)
    outer_face = at(0.0, side * (half - 0.004), 0.0) @ sideways(side)
    turned(bm, outer_face, [(0.0, 0.022), (0.004, 0.022), (0.006, 0.016), (0.006, 0.0)], PLASTIC)
    screws_in_a_circle(bm, outer_face, tread - 0.048, 5, radius=0.005)
    part = finish(bm, "robot_wheel_left" if side > 0 else "robot_wheel_right", scene, parent)
    part.location = (0.0, side * WHEEL_ASIDE, WHEEL_RADIUS)
    return part
