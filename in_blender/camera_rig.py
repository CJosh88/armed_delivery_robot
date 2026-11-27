"""
The robot as the scene sees it: a point on the floor that drives and turns, and
its camera, fixed above that point and looking ahead.

The camera is a body-worn one: a fisheye lens that takes in the width of a
room, and a shutter that, in a video, exposes the picture row after row.
"""

import math

import bpy
from bpy_extras import anim_utils

from in_blender.camera_shake import Shake
from in_blender.robot_motion import DrivePath

CAMERA_HEIGHT = 1.15
# Tilted a little towards the floor, like a camera worn on the chest, but no further: someone
# standing a metre in front of the robot has to stay in the frame up to the top of the head.
PITCH_DEGREES = -3.0

# The lens: an equisolid fisheye in front of a 1/3-inch sensor. A 1024 x 576 frame takes in 141.5
# degrees across and 76 up and down, with 7.7 pixels to the degree in the middle. An Axis W102
# body camera takes in 137 by 76 (its datasheet).
SENSOR_WIDTH_MM, FOCAL_LENGTH_MM = 5.376, 2.322

# The shutter of a video. Each row of the picture gathers light for EXPOSURE_SECONDS, and the rows
# are read out one after another, the top one first, over READ_OUT_SECONDS: what moves across the
# picture meanwhile is smeared, and leans. 1/60 s is what a body camera's sensor needs in a lit
# hall (src/camera_look/sensor.py); 20 ms is an estimate, no maker publishes it.
EXPOSURE_SECONDS, READ_OUT_SECONDS = 1 / 60, 0.020
# The camera shakes faster than the frames follow each other. Cycles bends and smears the picture
# within a frame only if it finds the camera in several places between one frame and the next.
KEYS_PER_FRAME = 4
MOTION_STEPS = 3              # Cycles then looks up the camera's place at 9 moments of the open shutter
# What Blender stores in a key that is joined to the next one by a straight line.
LINEAR = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value


class CameraRig:
    def __init__(self, scene: bpy.types.Scene):
        self.scene = scene
        # A quick video sets this to 1: Blender works the whole scene out again for every moment asked for.
        self.motion_steps = MOTION_STEPS
        self.base = bpy.data.objects.new("robot", None)
        # The mount carries the camera's shaking, so that the camera itself keeps one fixed aim.
        self.mount = bpy.data.objects.new("camera_mount", None)
        self.camera = camera = bpy.data.objects.new("robot_camera", bpy.data.cameras.new("robot_camera"))
        for item in (self.base, self.mount, camera):
            scene.collection.objects.link(item)
        self.mount.parent = self.base
        self.mount.location = (0.0, 0.0, CAMERA_HEIGHT)
        camera.parent = self.mount
        # A Blender camera looks down its own -Z. These turns make it look along the robot's +X, upright.
        camera.rotation_euler = (math.radians(90.0 + PITCH_DEGREES), 0.0, math.radians(-90.0))
        fit_lens(camera.data)
        scene.camera = camera

    def show(self, state: dict) -> None:
        self.place(state["robot"]["position"], state["robot"]["yaw_degrees"])

    def place(self, position: list[float], yaw_degrees: float) -> None:
        self.base.location = (position[0], position[1], 0.0)
        self.base.rotation_euler = (0.0, 0.0, math.radians(yaw_degrees))

    def play(self, shot: dict, clock) -> None:
        """The "robot" track of the shot (drives and turns) and its "jolts", as keys on the base and
        on the camera's mount, and the shutter set for filming at the clock's frame rate."""
        path = DrivePath(shot["start"]["robot"], shot["robot"])
        shake = Shake(shot["robot"], shot["jolts"])
        # From a frame before the first to a frame after the last: their shutters are open beyond them.
        keys = range((clock.frames_in(shot["seconds"]) + 1) * KEYS_PER_FRAME + 1)
        frames = [key / KEYS_PER_FRAME for key in keys]
        base_places, base_turns, mount_places, mount_turns = [], [], [], []
        for frame in frames:
            seconds = clock.seconds_at(frame)
            position, yaw, _ = path.at(seconds)
            offset, turn = shake.at(seconds, *path.pace_at(seconds))
            base_places.append((position[0], position[1], 0.0))
            base_turns.append((0.0, 0.0, math.radians(yaw)))
            mount_places.append((offset[0], offset[1], CAMERA_HEIGHT + offset[2]))
            mount_turns.append([math.radians(angle) for angle in turn])
        key_all(self.base, "location", frames, base_places)
        key_all(self.base, "rotation_euler", frames, base_turns)
        key_all(self.mount, "location", frames, mount_places)
        key_all(self.mount, "rotation_euler", frames, mount_turns)
        self.set_shutter(clock.fps)

    def set_shutter(self, fps: int) -> None:
        """Tells Cycles' motion blur what this camera's shutter does. It shows in the renders that
        have motion blur switched on (stage.py)."""
        open_seconds = EXPOSURE_SECONDS + READ_OUT_SECONDS       # from the first row's start to the last row's end
        self.scene.render.motion_blur_shutter = open_seconds * fps
        self.scene.render.motion_blur_position = "CENTER"
        self.scene.cycles.rolling_shutter_type = "TOP"
        self.scene.cycles.rolling_shutter_duration = EXPOSURE_SECONDS / open_seconds
        self.camera.cycles.motion_steps = self.motion_steps


def fit_lens(lens: bpy.types.Camera) -> None:
    lens.type = "PANO"
    lens.panorama_type = "FISHEYE_EQUISOLID"
    lens.sensor_fit = "HORIZONTAL"
    lens.sensor_width = SENSOR_WIDTH_MM
    lens.fisheye_lens = FOCAL_LENGTH_MM
    lens.fisheye_fov = math.pi          # where the lens goes black; the frame's corners are 83 degrees off its axis
    lens.clip_start = 0.02


def key_all(item: bpy.types.Object, name: str, frames: list[float], values: list) -> None:
    """Keys one property of an object at all the given frames, with a straight line from each key to
    the next. Written into the curves directly: keyframe_insert, called thousands of times, takes
    seconds, and it joins its keys by curves that run too fast half-way between two keys."""
    item.keyframe_insert(name, frame=frames[0])         # makes the curves, one for each coordinate
    animation = item.animation_data
    for curve in anim_utils.action_get_channelbag_for_slot(animation.action, animation.action_slot).fcurves:
        if curve.data_path == name:
            points = curve.keyframe_points
            points.clear()
            points.add(len(frames))
            points.foreach_set("co", [number for frame, value in zip(frames, values)
                                      for number in (frame, value[curve.array_index])])
            points.foreach_set("interpolation", [LINEAR] * len(frames))
            curve.update()
