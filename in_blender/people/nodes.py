"""
The few moves every material of the people and their things is built with:
adding a shader node, setting or joining its inputs, and the small sums between
nodes that come up again and again.
"""

import bpy


class Nodes:
    """One material under construction: a surface shader and the nodes that feed it."""

    def __init__(self, name: str):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.nodes, self.links = self.material.node_tree.nodes, self.material.node_tree.links
        self.surface = self.nodes["Principled BSDF"]

    def add(self, kind: str, inputs: dict | None = None, **settings):
        node = self.nodes.new(kind)
        for name, value in settings.items():
            setattr(node, name, value)
        self.set(node, inputs or {})
        return node

    def set(self, node, inputs: dict) -> None:
        """Gives each named input a fixed value, or joins it to another node's output."""
        for name, value in inputs.items():
            if isinstance(value, bpy.types.NodeSocket):
                self.links.new(value, node.inputs[name])
            else:
                node.inputs[name].default_value = value

    def spread(self, value, low_at: float, high_at: float, low: float, high: float):
        """Maps a value from the range low_at..high_at to the range low..high, and no further."""
        return self.add("ShaderNodeMapRange", {"Value": value, "From Min": low_at, "From Max": high_at,
                                               "To Min": low, "To Max": high}, clamp=True).outputs["Result"]

    def sum(self, first, second):
        return self.add("ShaderNodeMath", {0: first, 1: second}, operation="ADD").outputs["Value"]

    def times(self, first, second):
        return self.add("ShaderNodeMath", {0: first, 1: second}, operation="MULTIPLY").outputs["Value"]

    def mixed(self, share, first, second):
        """A colour between two colours; each may be fixed, as (red, green, blue), or come from another node."""
        ends = {name: (*colour, 1.0) if isinstance(colour, tuple) else colour
                for name, colour in (("A", first), ("B", second))}
        return self.add("ShaderNodeMix", {"Factor": share, **ends}, data_type="RGBA").outputs["Result"]

    def noise(self, place, scale: float, detail: float = 3.0, stretch: tuple = (1.0, 1.0, 1.0)):
        """A cloudy pattern between 0 and 1, laid out over `place`; stretch below 1 draws it out along that axis."""
        stretched = self.add("ShaderNodeMapping", {"Vector": place, "Scale": stretch}).outputs["Vector"]
        return self.add("ShaderNodeTexNoise", {"Vector": stretched, "Scale": scale, "Detail": detail}).outputs["Fac"]

    def bumps(self, height, strength: float, distance: float, on_top_of=None):
        """An unevenness of the surface itself, `distance` metres deep at most."""
        inputs = {"Height": height, "Strength": strength, "Distance": distance}
        if on_top_of is not None:
            inputs["Normal"] = on_top_of
        return self.add("ShaderNodeBump", inputs).outputs["Normal"]
