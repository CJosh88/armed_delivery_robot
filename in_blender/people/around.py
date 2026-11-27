"""
What a person has around them in one state of the world (src/scene_state.py):
the robot's camera and the robot's gripper, and for someone spraying a wall the
spot his can is at, each as a point in the person's own frame, which is the
frame poses are made in (posing.py). A pose uses them to be gripped, to aim a
blow or a can and to look at the robot.
"""

import math
from typing import NamedTuple

import bpy
from mathutils import Matrix, Vector

from in_blender.camera_rig import CAMERA_HEIGHT
from in_blender.robot_body.arm_acts import GRAB_POINT
from in_blender.robot_body.arm_rig import HOLD_POINT_NAME


class Around(NamedTuple):
    robot_camera: Vector | None     # the robot's eye
    gripper: Vector | None          # the middle of the robot's jaws when they are closed on an arm
    sprays_at: Vector | None = None     # the point of the wall his can is spraying, for someone who sprays

    def robot_in_front(self, within_degrees: float, no_further: float) -> bool:
        """Whether the robot is ahead of the person: no more than so many degrees to either side
        of straight ahead, and no more than so many metres away."""
        camera = self.robot_camera
        if camera is None or camera.x <= 0.0 or camera.to_2d().length > no_further:
            return False
        return abs(math.degrees(math.atan2(camera.y, camera.x))) <= within_degrees


# Nothing is known to be around: a pose is then made as it is with no robot to look at.
ALONE = Around(robot_camera=None, gripper=None)
# Where things are for an attacker who has turned on the robot a metre away, when no state says.
FACING_THE_ROBOT = Around(robot_camera=Vector((1.0, 0.0, CAMERA_HEIGHT)),
                          gripper=Vector((1.0 - GRAB_POINT[0], -GRAB_POINT[1], GRAB_POINT[2])))


def what_is_around(person: dict, state: dict) -> Around:
    """What one person of a state has around them."""
    into_own_frame = frame_of(person["position"], person["yaw_degrees"]).inverted()
    robot = frame_of(state["robot"]["position"], state["robot"]["yaw_degrees"])
    return Around(robot_camera=into_own_frame @ robot @ Vector((0.0, 0.0, CAMERA_HEIGHT)),
                  gripper=into_own_frame @ gripper_in_scene(robot, state["robot"]["gripping"]),
                  sprays_at=into_own_frame @ Vector(person["sprays_at"]) if "sprays_at" in person else None)


def frame_of(position: list[float], yaw_degrees: float) -> Matrix:
    """The frame of someone or something that stands at [x, y] and faces yaw: x ahead, y to the left, z up."""
    return Matrix.Translation((position[0], position[1], 0.0)) @ Matrix.Rotation(math.radians(yaw_degrees), 4, "Z")


def gripper_in_scene(robot: Matrix, gripping: bool) -> Vector:
    """Where the robot's arm holds its gripper, read off the arm itself (the robot's body is shown
    before the people). Without an arm in the scene, or while it is folded away, it is the point
    the arm is told to grip at."""
    hold = bpy.data.objects.get(HOLD_POINT_NAME)
    if hold is None or not gripping:
        return robot @ Vector(GRAB_POINT)
    bpy.context.view_layer.update()
    return hold.matrix_world.translation.copy()
