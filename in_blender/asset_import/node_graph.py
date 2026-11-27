"""
Short ways to add shader nodes to a material, for building a surface's wear and
dirt out of arithmetic on positions, noise and texture maps.

    graph = Graph(material)
    height = graph.xyz(graph.position())[2]
    low_down = graph.below(height, 0.0, 0.3)            # 1 at the floor, fading out 0.3 m up
    graph.set("Base Color", graph.mix(low_down, graph.current("Base Color"), DIRT))

Wherever a value is asked for, a node socket, a number or an (r, g, b) colour will do.
"""

import bpy

from in_blender.asset_import.materials import socket


def as_colour(value) -> tuple:
    """What a colour input takes: a number becomes a grey, an (r, g, b) gets full alpha."""
    if isinstance(value, (int, float)):
        return value, value, value, 1.0
    return *value[:3], 1.0


class Graph:
    def __init__(self, material: bpy.types.Material):
        self.material = material
        self.nodes, self.links = material.node_tree.nodes, material.node_tree.links
        self.shader = self.nodes["Principled BSDF"]

    def feed(self, value, target) -> None:
        """Connects a socket to the target input, or writes a plain value into it."""
        if isinstance(value, bpy.types.NodeSocket):
            self.links.new(value, target)
        elif target.type == "RGBA":
            target.default_value = as_colour(value)
        else:
            target.default_value = value

    def current(self, name: str):
        """What feeds a shader input now: the socket linked to it, or its plain value."""
        target = self.shader.inputs[name]
        if target.links:
            return target.links[0].from_socket
        value = target.default_value
        return value if isinstance(value, float) else tuple(value)

    def set(self, name: str, value) -> None:
        self.feed(value, self.shader.inputs[name])

    def math(self, operation: str, first, second=0.0, third=0.0, clamp: bool = False):
        node = self.nodes.new("ShaderNodeMath")
        node.operation, node.use_clamp = operation, clamp
        for value, target in zip((first, second, third), node.inputs):
            self.feed(value, target)
        return node.outputs["Value"]

    def mix(self, factor, first, second, blend: str = "MIX"):
        """Colour between first (factor 0) and second (factor 1)."""
        node = self.nodes.new("ShaderNodeMix")
        node.data_type, node.blend_type = "RGBA", blend
        self.feed(factor, socket(node.inputs, "Factor_Float"))
        self.feed(first, socket(node.inputs, "A_Color"))
        self.feed(second, socket(node.inputs, "B_Color"))
        return socket(node.outputs, "Result_Color")

    def scaled(self, colour, amount):
        """The colour made brighter or darker: every channel times amount."""
        return self.mix(1.0, colour, amount, blend="MULTIPLY")

    def blend(self, factor, first, second):
        """Number between first (factor 0) and second (factor 1)."""
        node = self.nodes.new("ShaderNodeMix")
        node.data_type = "FLOAT"
        self.feed(factor, socket(node.inputs, "Factor_Float"))
        self.feed(first, socket(node.inputs, "A_Float"))
        self.feed(second, socket(node.inputs, "B_Float"))
        return socket(node.outputs, "Result_Float")

    def above(self, value, low: float, high: float):
        """0 where value is under low, 1 where it is over high, a smooth step between."""
        node = self.nodes.new("ShaderNodeMapRange")
        node.interpolation_type = "SMOOTHSTEP"
        self.feed(value, node.inputs["Value"])
        node.inputs["From Min"].default_value, node.inputs["From Max"].default_value = low, high
        return node.outputs["Result"]

    def below(self, value, low: float, high: float):
        """1 where value is under low, 0 where it is over high, a smooth step between."""
        return self.math("SUBTRACT", 1.0, self.above(value, low, high))

    def within(self, value, low: float, high: float, edge: float):
        """1 where value lies between low and high, fading to 0 over edge beyond either end."""
        return self.math("MULTIPLY", self.above(value, low - edge, low), self.below(value, high, high + edge))

    def position(self):
        """Where the shaded point is in the scene, in metres."""
        return self.nodes.new("ShaderNodeNewGeometry").outputs["Position"]

    def uv(self):
        return self.nodes.new("ShaderNodeUVMap").outputs["UV"]

    def xyz(self, vector) -> tuple:
        node = self.nodes.new("ShaderNodeSeparateXYZ")
        self.feed(vector, node.inputs["Vector"])
        return tuple(node.outputs)

    def vector(self, x, y, z=0.0):
        node = self.nodes.new("ShaderNodeCombineXYZ")
        for value, target in zip((x, y, z), node.inputs):
            self.feed(value, target)
        return node.outputs["Vector"]

    def placed(self, vector, scale: tuple = (1.0, 1.0, 1.0), shift: tuple = (0.0, 0.0, 0.0)):
        """The vector multiplied by scale and then moved by shift."""
        node = self.nodes.new("ShaderNodeMapping")
        self.feed(vector, node.inputs["Vector"])
        node.inputs["Scale"].default_value, node.inputs["Location"].default_value = scale, shift
        return node.outputs["Vector"]

    def noise(self, vector, scale: float, detail: float = 2.0, roughness: float = 0.5):
        """Cloudy values around 0.5; scale is how many features fit into one unit of the vector."""
        node = self.nodes.new("ShaderNodeTexNoise")
        self.feed(vector, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value, node.inputs["Roughness"].default_value = detail, roughness
        return node.outputs["Fac"]

    def picture(self, image: bpy.types.Image, vector, repeat: bool = True):
        """The colour and alpha outputs of an image looked up at vector."""
        node = self.nodes.new("ShaderNodeTexImage")
        node.image, node.extension = image, "REPEAT" if repeat else "EXTEND"
        self.feed(vector, node.inputs["Vector"])
        return node.outputs["Color"], node.outputs["Alpha"]

    def channels(self, colour) -> tuple:
        node = self.nodes.new("ShaderNodeSeparateColor")
        self.feed(colour, node.inputs["Color"])
        return tuple(node.outputs)

    def brightness(self, colour):
        node = self.nodes.new("ShaderNodeRGBToBW")
        self.feed(colour, node.inputs["Color"])
        return node.outputs["Val"]
