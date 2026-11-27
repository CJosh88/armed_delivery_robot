"""
The television of the TV scenario: a flat screen on a bracket on the hall's
wall. While the state's "tv_on" holds it shows static, a different one in every
picture: in a replay it changes from frame to frame, and in a session of stills
from one still to the next. Switched off, the screen is dark glass.
"""

import bpy

from in_blender.warehouse.things import materials
from in_blender.warehouse.things.placing import FACE, frame_of
from in_blender.warehouse.things.shapes import Shape

CENTRE_HEIGHT = 1.1
CASE, SCREEN = (0.84, 0.04, 0.52), (0.79, 0.455)
BRACKET = (0.3, 0.035, 0.3)             # what holds the case off the wall
SPECK = (0.005, 1.0, 0.0025)            # the size of one speck of static: across, (through the glass,) upright
BRIGHTNESS, CONTRAST = 2.2, 2.0         # the brightest speck, and the power that pushes most specks towards dark
STATIC_TINT = (0.82, 0.88, 1.0)


class Television:
    def __init__(self, scene: bpy.types.Scene, thing: dict):
        frame = frame_of(scene, thing)
        front = -FACE - BRACKET[1] - CASE[1]
        shape = Shape("television")
        shape.box((0.0, -FACE - BRACKET[1] / 2, CENTRE_HEIGHT), BRACKET, materials.zinc())
        shape.box((0.0, front + CASE[1] / 2, CENTRE_HEIGHT), CASE, materials.black_plastic())
        lamp_x, lamp_z = CASE[0] / 2 - 0.035, CENTRE_HEIGHT - CASE[2] / 2 + 0.014
        standby = materials.lamp("television lamp", (1.0, 0.03, 0.02), 4.0)
        shape.bar((lamp_x, front, lamp_z), (lamp_x, front - 0.001, lamp_z), 0.003, standby, sides=10)
        shape.finish(frame, rounding=0.004)
        glass = Shape("television screen")
        glass.box((0.0, front - 0.0005, CENTRE_HEIGHT + 0.008), (SCREEN[0], 0.001, SCREEN[1]), self.screen_material())
        glass.finish(frame, rounding=0.0)
        self.stills = 0

    def screen_material(self) -> bpy.types.Material:
        """Dark glass that glows in specks. Two numbers steer it: whether the set is on, and which static it shows."""
        material = materials.plain("television screen", (0.004, 0.004, 0.005), roughness=0.1)
        nodes, links = material.node_tree.nodes, material.node_tree.links
        self.switch, self.moment = nodes.new("ShaderNodeValue"), nodes.new("ShaderNodeValue")
        place, specks = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeVectorMath")
        noise = nodes.new("ShaderNodeTexWhiteNoise")
        specks.operation, noise.noise_dimensions = "SNAP", "4D"
        specks.inputs[1].default_value = SPECK
        harsh, glow = nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeMath")
        harsh.operation, glow.operation = "POWER", "MULTIPLY"
        harsh.inputs[1].default_value = CONTRAST
        links.new(place.outputs["Object"], specks.inputs[0])
        links.new(specks.outputs["Vector"], noise.inputs["Vector"])
        links.new(self.moment.outputs[0], noise.inputs["W"])
        links.new(noise.outputs["Value"], harsh.inputs[0])
        links.new(harsh.outputs["Value"], glow.inputs[0])
        links.new(self.switch.outputs[0], glow.inputs[1])
        shader = nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value = (*STATIC_TINT, 1.0)
        boost = nodes.new("ShaderNodeMath")
        boost.operation = "MULTIPLY"
        boost.inputs[1].default_value = BRIGHTNESS
        links.new(glow.outputs["Value"], boost.inputs[0])
        links.new(boost.outputs["Value"], shader.inputs["Emission Strength"])
        return material

    def set(self, is_on: bool, moment: int) -> None:
        self.switch.outputs[0].default_value = 1.0 if is_on else 0.0
        self.moment.outputs[0].default_value = float(moment)

    def show(self, state: dict) -> None:
        self.stills += 1
        self.set(state["tv_on"], self.stills)

    def play(self, shot: dict, clock) -> None:
        """Keys the static anew on every frame of the shot, on or off as the shot's changes have it at that moment."""
        for frame in range(1, clock.frames_in(shot["seconds"]) + 1):
            seconds = (frame - 1) / clock.fps
            switched = [change["tv_on"] for change in shot["changes"] if change["at"] <= seconds]
            self.set(switched[-1] if switched else shot["start"]["tv_on"], frame)
            for value in (self.switch, self.moment):
                value.outputs[0].keyframe_insert("default_value", frame=frame)
