"""
The pool of blood that spreads on the floor from under someone shot: dark,
wet enough to mirror the lamps, thin and redder at its rim, and with an edge
that runs further one way than another, as blood does on a floor that is not
quite level.

It is a level square just above the floor that shows nothing but the pool.
The pool's outline is fixed to the floor, so blood that spreads reaches one
place after another and never slides. How far it has spread is the fourth
number of the square's colour: 0 for no pool yet, 1 for all of it.
"""

import bpy
from mathutils import Vector

from in_blender.people.nodes import Nodes

MATERIAL = "blood spreading on floor"
PLANE = 1.4                     # the square's width, metres
OVER_FLOOR = 0.002              # its height: clear of the floor, and of the pool of someone beaten (blood.py)
FULL_REACH = 0.36               # metres from its middle the pool gets to on a floor that neither helps nor hinders it
# The floor's dips and rises, a few to the metre: there the blood gets this share further than that, or less far.
LOBES_TO_THE_METRE, LOBED = 2.6, 0.45
# Its small unevenness moves the edge by so many metres more.
RIPPLES_TO_THE_METRE, RIPPLED = 7.0, 0.03
# Blood standing on a floor is nearly black and mirrors the lamps. Within RIM metres of its edge it is thin, and red.
DEEP, THIN, MIRRORS = (0.028, 0.0015, 0.0012), (0.08, 0.004, 0.003), 0.08
RIM = 0.012
EDGE = 0.004                    # metres over which the thinnest of it lets the floor through
SWELLS_BY = 0.002               # metres the pool stands above the floor, rounded off towards its edge


class Pool:
    def __init__(self, scene: bpy.types.Scene, name: str):
        half = PLANE / 2
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(-half, -half, 0.0), (half, -half, 0.0), (half, half, 0.0), (-half, half, 0.0)], [], [(0, 1, 2, 3)])
        mesh.materials.append(bpy.data.materials.get(MATERIAL) or blood_on_floor())
        self.square = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(self.square)

    def show(self, middle: Vector, spread: float) -> None:
        """The pool round that point of the floor, spread so far: 0 for none yet, 1 for all of it."""
        self.square.location = (middle.x, middle.y, OVER_FLOOR)
        self.square.color[3] = spread
        self.square.hide_render = spread <= 0.0

    def hide(self) -> None:
        self.square.color[3] = 0.0
        self.square.hide_render = True

    def key(self, frame: int) -> None:
        self.square.keyframe_insert("color", index=3, frame=frame)
        self.square.keyframe_insert("hide_render", frame=frame)


def blood_on_floor() -> bpy.types.Material:
    """Clear outside the pool's outline, blood inside it. The outline is where a point's distance from the
    middle, made longer or shorter by the floor there, is what the pool has spread to."""
    nodes = Nodes(MATERIAL)
    place = nodes.add("ShaderNodeTexCoord").outputs["Object"]
    spread = nodes.add("ShaderNodeObjectInfo").outputs["Alpha"]
    straight = nodes.add("ShaderNodeVectorMath", {0: place}, operation="LENGTH").outputs["Value"]
    lobes = nodes.spread(nodes.noise(place, LOBES_TO_THE_METRE, 1.0), 0.2, 0.8, 1.0 + LOBED, 1.0 - LOBED)
    ripples = nodes.spread(nodes.noise(place, RIPPLES_TO_THE_METRE, 3.0), 0.2, 0.8, -RIPPLED, RIPPLED)
    distance = nodes.sum(nodes.times(straight, lobes), ripples)
    reach = nodes.times(spread, FULL_REACH)
    inside_by = nodes.add("ShaderNodeMath", {0: reach, 1: distance}, operation="SUBTRACT").outputs["Value"]
    thick = nodes.add("ShaderNodeMapRange", {"Value": inside_by, "From Min": 0.0, "From Max": RIM},
                      interpolation_type="SMOOTHSTEP").outputs["Result"]
    nodes.set(nodes.surface, {"Base Color": nodes.mixed(thick, THIN, DEEP), "Roughness": MIRRORS,
                              "Alpha": nodes.spread(inside_by, 0.0, EDGE, 0.0, 1.0),
                              "Normal": nodes.bumps(thick, 1.0, SWELLS_BY)})
    return nodes.material
