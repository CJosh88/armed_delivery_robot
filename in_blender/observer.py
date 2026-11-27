"""
A second camera that can stand anywhere, to look at the scene from outside the
robot: for checking a pose while building it, and for views the robot never had.
"""

import bpy
from mathutils import Vector


class Observer:
    def __init__(self, scene: bpy.types.Scene):
        self.camera = bpy.data.objects.new("observer", bpy.data.cameras.new("observer"))
        self.camera.data.clip_start = 0.05
        scene.collection.objects.link(self.camera)

    def aim(self, view: dict) -> bpy.types.Object:
        """view is {"from": [x, y, z], "at": [x, y, z]}, with "lens" in millimetres if 35 will not do."""
        position, target = Vector(view["from"]), Vector(view["at"])
        self.camera.location = position
        self.camera.rotation_euler = (target - position).to_track_quat("-Z", "Y").to_euler()
        self.camera.data.lens = view.get("lens", 35.0)
        return self.camera
