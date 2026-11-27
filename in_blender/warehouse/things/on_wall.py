"""
A canvas on the face of one of the hall's walls: a rectangle of the wall in
which something is laid into the wall's own material, so that the bricks and
their joints still show under it. Sprayed paint (graffiti.py) and the blood of
someone shot against the wall (people/blood_on_wall.py) are laid on that way.

What is laid on is a picture with two numbers for every point of the canvas:
how thickly it is covered, and the moment it was covered (sprayed.py). One
number of the material says what moment it is now, and whatever was laid on
after that is not there yet. What was laid on just before is still wet.

A canvas can be moved to another place on the hall's walls at any time.
"""

import bpy

from in_blender.asset_import.node_graph import Graph
from in_blender.warehouse.building.floor_wear import as_image
from in_blender.warehouse.things.sprayed import Coat

HALL_WALL = "wall_0"            # the material of the hall's walls (building/surfaces.py; the hall is space 0)
ON_THE_WALL = 0.02              # metres in front of or behind the wall's face that still count as the wall
NOWHERE = (0.0, 0.0, -100.0)    # where a canvas is that is to show nothing


class WallCanvas:
    def __init__(self, width: float, height: float):
        self.width, self.height = width, height
        self.graph = graph = Graph(bpy.data.materials[HALL_WALL])
        self.corner, self.along, self.faces = (graph.nodes.new("ShaderNodeCombineXYZ") for _ in range(3))
        self.now = graph.nodes.new("ShaderNodeValue")
        from_corner = vector_math(graph, "SUBTRACT", graph.position(), self.corner.outputs["Vector"])
        across = vector_math(graph, "DOT_PRODUCT", from_corner, self.along.outputs["Vector"])
        out_of_wall = vector_math(graph, "DOT_PRODUCT", from_corner, self.faces.outputs["Vector"])
        up = graph.xyz(from_corner)[2]
        self.on_canvas = graph.vector(graph.math("DIVIDE", across, width), graph.math("DIVIDE", up, height))
        self.on_wall = graph.within(out_of_wall, -ON_THE_WALL, ON_THE_WALL, edge=0.002)
        self.place(NOWHERE, (1.0, 0.0), (0.0, -1.0))

    def place(self, corner: tuple, along: tuple, faces: tuple) -> None:
        """Puts the canvas's lower left corner at a point of the scene, on a wall that faces the
        level way `faces`, the canvas running along the wall the level way `along`."""
        for node, vector in ((self.corner, corner), (self.along, (*along, 0.0)), (self.faces, (*faces, 0.0))):
            for value, entry in zip(vector, node.inputs):
                entry.default_value = value

    def lay_on(self, name: str, coat: Coat, colour: tuple, wet: float, dry: float, dries_over: float) -> None:
        """Mixes one coat into the wall, as much of it as was laid on by now. wet and dry are its
        roughness when just laid on and once `dries_over` of the canvas's time has passed since."""
        graph = self.graph
        nothing = coat.cover * 0.0
        looked_up, _ = graph.picture(as_image(name, [coat.cover, coat.made_at, nothing, nothing]), self.on_canvas, repeat=False)
        looked_up.node.extension = "CLIP"       # beyond the canvas there is none of it
        cover, made_at, _ = graph.channels(looked_up)
        since = graph.math("SUBTRACT", self.now.outputs["Value"], made_at)
        there = graph.math("MULTIPLY", graph.math("GREATER_THAN", since, 0.0), self.on_wall)
        covered = graph.math("MULTIPLY", cover, there)
        roughness = graph.blend(graph.below(since, 0.0, dries_over), dry, wet)
        graph.set("Base Color", graph.mix(covered, graph.current("Base Color"), tuple(colour)))
        graph.set("Roughness", graph.blend(covered, graph.current("Roughness"), roughness))

    def show(self, now: float) -> None:
        """Shows what had been laid on by that moment of the canvas's own time."""
        self.now.outputs["Value"].default_value = now

    def key(self, frame: float) -> None:
        """Keys the moment it is now, and where the canvas is, at a frame of a shot. Between two
        keys the moment runs on evenly."""
        tree = self.now.id_data
        self.now.outputs["Value"].keyframe_insert("default_value", frame=frame)
        for node in (self.corner, self.along, self.faces):
            for entry in node.inputs:
                entry.keyframe_insert("default_value", frame=frame)
        for curve in tree.animation_data.action.fcurves:
            for point in curve.keyframe_points:
                point.interpolation = "LINEAR"


def vector_math(graph: Graph, operation: str, first, second):
    """One step of arithmetic on vectors; a dot product comes out as a number."""
    node = graph.nodes.new("ShaderNodeVectorMath")
    node.operation = operation
    for value, target in zip((first, second), node.inputs):
        graph.feed(value, target)
    return node.outputs["Value" if operation == "DOT_PRODUCT" else "Vector"]
