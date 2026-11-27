"""
A spray can: a small tin of paint, 52 millimetres across and just under 20
centimetres tall, its body painted the colour of what is in it, with a bare
tin shoulder and a white button on top.

Its own origin is where a hand holds it, and its +Z runs up through the button,
which is how Character.hold takes a thing: the fist closes round the body and
the jet leaves along +X, the way the knuckles point.
"""

import math

import bpy
from mathutils import Matrix, Vector

from in_blender.people.bat import turned_mesh
from in_blender.people.nodes import Nodes

HEIGHT, RADIUS = 0.196, 0.026
HELD_AT = 0.095             # metres from the can's foot to the middle of the hand that holds it
# (metres from the foot, radius): the rolled foot, the body, the shoulder, the valve's cup, the button.
PROFILE = [(0.0, 0.0), (0.0, 0.0225), (0.003, RADIUS), (0.150, RADIUS), (0.155, 0.0245), (0.165, 0.0190),
           (0.171, 0.0138), (0.175, 0.0128), (0.177, 0.0080), (0.179, 0.0074), (0.195, 0.0074), (HEIGHT, 0.0060),
           (HEIGHT, 0.0)]
BODY_ENDS, BUTTON_BEGINS = 0.151, 0.178         # metres from the foot
BAND_FROM, BAND_TO = 0.030, 0.052               # the white band printed round the body
TIN, WHITE = (0.62, 0.62, 0.60), (0.80, 0.80, 0.78)
LIES_TURNED = 25.0          # a can on the floor lies this many degrees off the way it is told to point


class SprayCan:
    def __init__(self, scene: bpy.types.Scene):
        self.object = bpy.data.objects.new("spray can", turned_mesh("spray can", PROFILE, HELD_AT))
        self.paint = PaintedTin("spray can in hand")
        self.object.data.materials.append(self.paint.material)
        shade_smooth(self.object)
        scene.collection.objects.link(self.object)

    def show_paint(self, colour: list[float], frame: float | None = None) -> None:
        """The colour of the body: that of the paint he is spraying."""
        self.paint.colour.outputs["Color"].default_value = (*colour, 1.0)
        if frame is not None:
            self.paint.colour.outputs["Color"].keyframe_insert("default_value", frame=frame)

    def lie(self, position: list[float], yaw_degrees: float, frame: float | None = None) -> None:
        """On its side on the floor with its middle at [x, y], the button pointing along yaw."""
        self.object.matrix_world = lying_at(position, yaw_degrees)
        if frame is not None:
            self.object.keyframe_insert("location", frame=frame)
            self.object.keyframe_insert("rotation_euler", frame=frame)

    def hide(self, hidden: bool, frame: float | None = None) -> None:
        self.object.hide_render = hidden
        if frame is not None:
            self.object.keyframe_insert("hide_render", frame=frame)


class PaintedTin:
    """The can's material, and the node that holds the colour of its body."""

    def __init__(self, name: str):
        nodes = Nodes(name)
        self.material, self.colour = nodes.material, nodes.add("ShaderNodeRGB")
        place = nodes.add("ShaderNodeTexCoord").outputs["Object"]
        up = nodes.add("ShaderNodeSeparateXYZ", {"Vector": place}).outputs["Z"]
        from_foot = nodes.add("ShaderNodeMath", {0: up, 1: HELD_AT}, operation="ADD").outputs["Value"]
        on_band = nodes.times(step(nodes, from_foot, BAND_FROM), step(nodes, from_foot, BAND_TO, rising=False))
        on_tin = step(nodes, from_foot, BODY_ENDS)
        on_button = step(nodes, from_foot, BUTTON_BEGINS)
        body = nodes.mixed(on_band, self.colour.outputs["Color"], WHITE)
        nodes.set(nodes.surface, {
            "Base Color": nodes.mixed(on_button, nodes.mixed(on_tin, body, TIN), WHITE),
            "Metallic": nodes.times(on_tin, step(nodes, from_foot, BUTTON_BEGINS, rising=False)),
            "Roughness": nodes.spread(on_tin, 0.0, 1.0, 0.32, 0.26),
        })


def step(nodes: Nodes, value, at: float, rising: bool = True):
    """0 below `at` and 1 above it, or the other way round."""
    low, high = (0.0, 1.0) if rising else (1.0, 0.0)
    return nodes.spread(value, at - 0.0005, at + 0.0005, low, high)


def shade_smooth(can: bpy.types.Object) -> None:
    """Round where it is round, with an edge wherever the profile has a corner."""
    for polygon in can.data.polygons:
        polygon.use_smooth = True
    sharp = can.modifiers.new("corners", "EDGE_SPLIT")
    sharp.split_angle = math.radians(40.0)


def lying_at(position: list[float], yaw_degrees: float) -> Matrix:
    along = Matrix.Rotation(math.radians(yaw_degrees + LIES_TURNED), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y")
    points = along.col[2].to_3d()                   # from the foot to the button
    middle = Vector((position[0], position[1], RADIUS))
    return Matrix.Translation(middle + points * (HELD_AT - HEIGHT / 2)) @ along


def spare_can(scene: bpy.types.Scene, place: tuple[float, float], colour: list[float]) -> bpy.types.Object:
    """A can standing on the floor at [x, y], with the body of that colour."""
    can = bpy.data.objects.new("spare spray can", turned_mesh("spare spray can", PROFILE, HELD_AT))
    paint = PaintedTin("spare spray can")
    paint.colour.outputs["Color"].default_value = (*colour, 1.0)
    can.data.materials.append(paint.material)
    shade_smooth(can)
    can.location = (place[0], place[1], HELD_AT)
    scene.collection.objects.link(can)
    return can
