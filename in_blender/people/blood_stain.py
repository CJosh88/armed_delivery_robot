"""
The stain a gunshot wound makes in the clothes of whoever is shot: wet and
darkest round the hole, damp and dark red further out, ragged at its edge, and
growing as the blood soaks outwards (bleeding.py says how far it has got).

It is laid over the cloth's own material as the blood of a beating is
(blood.py), fixed to the body as it stands at rest. Two numbers of the
material say where the shot went in and how far the stain reaches from there.
With a reach of 0 the material is what it was.
"""

import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from in_blender.people.blood import DRYING, RAGGED, WANDERS_ON_BODY, Over

CLOTH = "cloth"                         # how the name of a material ends that can soak up blood
# A point inside the chest, in the character's frame: the shot went in where the way from here towards
# the gun leaves the body. It is a little to his left, and low enough to come out below an armpit.
INSIDE_CHEST = (0.0, 0.05, 1.27)
DAMP, WET = (0.045, 0.004, 0.004), (0.02, 0.0015, 0.0015)  # soaked into a brown hoodie, and standing in it
WET_SHINE = 0.3                         # how rough the cloth is where blood stands in it
WET_WITHIN = 0.55                       # of the stain's reach
EDGE = 0.008                            # metres over which the stain ends: cloth draws blood on a little, unevenly
WOUND, REACH = "shot went in at", "blood has soaked to"     # the nodes that hold the two numbers


class Stain:
    def __init__(self, body: bpy.types.Object):
        mesh = body.data
        self.at_rest = BVHTree.FromPolygons([vertex.co for vertex in mesh.vertices], [face.vertices for face in mesh.polygons])
        cloths = [slot.material for slot in body.material_slots if slot.material.name.endswith(CLOTH)]
        for cloth in cloths:
            soak(cloth)
        self.trees = [cloth.node_tree for cloth in cloths]

    def went_in(self, from_degrees: float) -> Vector:
        """Where a shot went in that came from that side (0 from straight ahead, 90 from the left):
        a point of the body's surface as it stands at rest."""
        towards_gun = Vector((math.cos(math.radians(from_degrees)), math.sin(math.radians(from_degrees)), 0.0))
        return self.at_rest.ray_cast(Vector(INSIDE_CHEST), towards_gun)[0]

    def show(self, wound: Vector, reach: float) -> None:
        """The stain round that point of the body at rest, reaching so many metres from it."""
        for tree in self.trees:
            tree.nodes[WOUND].inputs[1].default_value = wound
            tree.nodes[REACH].outputs[0].default_value = reach

    def hide(self) -> None:
        for tree in self.trees:
            tree.nodes[REACH].outputs[0].default_value = 0.0

    def key(self, frame: int) -> None:
        for tree in self.trees:
            tree.nodes[REACH].outputs[0].keyframe_insert("default_value", frame=frame)


def soak(material: bpy.types.Material) -> None:
    """Lays the stain over a cloth: its colour, its shine and no fuzz where the cloth is soaked."""
    over = Over(material)
    at_rest = over.add("ShaderNodeAttribute", attribute_name="rest_position").outputs["Vector"]
    from_wound = over.add("ShaderNodeVectorMath", {0: at_rest}, operation="SUBTRACT")
    from_wound.name = WOUND
    reach = over.add("ShaderNodeValue")
    reach.name = REACH
    straight = over.add("ShaderNodeVectorMath", {0: from_wound.outputs["Vector"]}, operation="LENGTH").outputs["Value"]
    # The edge wanders because the blood has further to go one way than another.
    distance = over.times(straight, over.spread(over.noise(at_rest, WANDERS_ON_BODY, 3.0), 0.25, 0.75, 1.0 - RAGGED, 1.0 + RAGGED))
    damp = within(over, distance, reach.outputs[0])
    wet = within(over, distance, over.times(reach.outputs[0], WET_WITHIN))
    fuzz = over.surface.inputs["Sheen Weight"]
    over.set(over.surface, {
        "Base Color": over.mixed(wet, over.mixed(damp, over.now("Base Color"), DAMP), WET),
        "Roughness": between(over, wet, between(over, damp, over.now("Roughness"), DRYING), WET_SHINE),
        "Sheen Weight": between(over, damp, fuzz.default_value, 0.0)})


def within(over: Over, distance, reach):
    """1 where the distance is inside the reach, 0 where it is beyond it."""
    inside_by = over.add("ShaderNodeMath", {0: reach, 1: distance}, operation="SUBTRACT").outputs["Value"]
    return over.spread(inside_by, 0.0, EDGE, 0.0, 1.0)


def between(over: Over, share, first, second):
    """A number between two numbers; each may be fixed or come from another node."""
    return over.add("ShaderNodeMix", {"Factor": share, "A": first, "B": second}).outputs["Result"]


def place_now(body: bpy.types.Object, at_rest: Vector) -> Vector:
    """Where a point of the body's surface is in the scene as the body is posed now. The point is
    given as it is on the body at rest."""
    vertices = body.data.vertices
    nearest = min(range(len(vertices)), key=lambda number: (vertices[number].co - at_rest).length_squared)
    bpy.context.view_layer.update()
    posed = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return posed.matrix_world @ posed.data.vertices[nearest].co
