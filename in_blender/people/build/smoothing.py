"""
Rounds the avatars off. They are made of seven to eight thousand flat
triangles, which shows at a metre as straight edges along the outline of a
head, an elbow, a finger. A subdivision surface, worked out after the pose, puts
sixteen smaller faces on a smooth surface in the place of each triangle.

Two things keep it from doing harm. Subdividing pulls every open border of a
mesh inwards, which would part the lips, open the eyelids and tear a helmet at
the seams of its pieces: so the borders of the head's surfaces are pinned where
they are. And the edges the library marks as hard (the rim of a helmet, the
welt of a boot) stay hard.
"""

from collections import Counter

import bpy

from in_blender.people.build.surfaces import EYES, FACE, HELMET, MOUTH, Surface

LEVELS = 2                                      # each level cuts every face into four
KEEP_THEIR_BORDERS = (FACE, MOUTH, EYES, HELMET)


def smooth(body: bpy.types.Object, surfaces: list[Surface]) -> None:
    mesh = body.data
    pin_borders(mesh, [index for index, surface in enumerate(surfaces) if surface.kind in KEEP_THEIR_BORDERS])
    keep_hard_edges(mesh)
    # Skin that hangs between two bones keeps its thickness where they bend or twist against each
    # other, instead of caving in: at the elbows, the knees, along a twisted forearm.
    next(modifier for modifier in body.modifiers if modifier.type == "ARMATURE").use_deform_preserve_volume = True
    rounding = body.modifiers.new("smooth", "SUBSURF")
    # Only renders need the smooth surface; without it, moving through a shot's frames stays quick.
    rounding.levels, rounding.render_levels = 0, LEVELS
    # Worked out the cheap way. Cycles asks for the surface again at the opening and the closing of
    # the shutter of every video frame, and the exact limit surface nearly doubled a frame's time.
    rounding.quality, rounding.use_limit_surface = 1, False


def pin_borders(mesh: bpy.types.Mesh, slots: list[int]) -> None:
    """Pins the vertices along the open borders of the faces in these material slots."""
    uses = Counter(loop.edge_index for loop in mesh.loops)
    pinned = mesh.attributes.new("crease_vert", "FLOAT", "POINT")
    for polygon in mesh.polygons:
        if polygon.material_index in slots:
            for loop_index in polygon.loop_indices:
                edge = mesh.edges[mesh.loops[loop_index].edge_index]
                if uses[edge.index] == 1:
                    for vertex in edge.vertices:
                        pinned.data[vertex].value = 1.0


def keep_hard_edges(mesh: bpy.types.Mesh) -> None:
    creases = mesh.attributes.new("crease_edge", "FLOAT", "EDGE")
    for edge in mesh.edges:
        if edge.use_edge_sharp:
            creases.data[edge.index].value = 1.0
