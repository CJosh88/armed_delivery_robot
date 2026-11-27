"""
The few ways of making a machine part that the whole robot is built from: a
part turned on a lathe, a beam with a rounded section, a screw head. Each adds
its faces to a mesh under construction, placed there by a matrix; `finish`
turns the mesh into an object whose hard edges are rounded a little, because a
perfectly sharp edge never catches the light and is what gives a model away.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from in_blender.robot_body import materials

AROUND = 40                             # faces around a turned part
CORNER_STEPS = 5                        # faces round each corner of a beam's section
EDGE_ROUNDING = 0.0015                  # metres
HARD_EDGE_DEGREES = 32.0                # edges bent more than this are rounded; flatter ones are shaded smooth

# A turned part's axis is its own z, and a beam runs along its own x. These stand them another way.
UNTURNED = Matrix.Identity(4)
ALONG_X = Matrix.Rotation(math.radians(90.0), 4, "Y")           # a turned part's axis along x
BACK_ALONG_X = Matrix.Rotation(math.radians(-90.0), 4, "Y")     # the same, pointing the other way
ALONG_Y = Matrix.Rotation(math.radians(-90.0), 4, "X")          # a turned part's axis along y
UPRIGHT = BACK_ALONG_X                                          # a beam standing up along z
ACROSS = Matrix.Rotation(math.radians(90.0), 4, "Z")            # a beam running along y


def at(x: float, y: float, z: float) -> Matrix:
    return Matrix.Translation((x, y, z))


def sideways(side: float) -> Matrix:
    """Stands a turned part's axis along y: pointing left for side 1, right for side -1."""
    return Matrix.Rotation(math.radians(-90.0 * side), 4, "X")


def turned(bm: bmesh.types.BMesh, place: Matrix, profile: list[tuple], material: int, around: int = AROUND) -> None:
    """A part turned about its own z. profile lists (z, radius) pairs going out from the axis, up
    and back in. An end at radius 0 closes to a point; any other end is capped flat."""
    rings = [ring(bm, place, z, radius, around) for z, radius in profile]
    for lower, upper in zip(rings, rings[1:]):
        skin(bm, lower, upper, material)
    cap(bm, rings[0][::-1], material)
    cap(bm, rings[-1], material)


def ring(bm: bmesh.types.BMesh, place: Matrix, z: float, radius: float, around: int) -> list:
    if radius == 0.0:
        return [bm.verts.new(place @ Vector((0.0, 0.0, z)))]
    turns = [2 * math.pi * number / around for number in range(around)]
    return [bm.verts.new(place @ Vector((radius * math.cos(turn), radius * math.sin(turn), z))) for turn in turns]


def beam(bm: bmesh.types.BMesh, place: Matrix, stations: list[tuple], material: int, corner_steps: int = CORNER_STEPS) -> None:
    """A closed shell with a rounded rectangular section, drawn along its own x through the
    stations (x, width along y, height along z, corner radius)."""
    loft(bm, place, [(x, rounded_rectangle(width, height, radius, corner_steps))
                     for x, width, height, radius in stations], material)


def loft(bm: bmesh.types.BMesh, place: Matrix, sections: list[tuple], material: int) -> None:
    """A closed shell through sections (x, outline), each outline a list of (y, z) points going
    anticlockwise when seen from further along x. Every outline needs the same number of points."""
    rings = [[bm.verts.new(place @ Vector((x, y, z))) for y, z in outline] for x, outline in sections]
    for lower, upper in zip(rings, rings[1:]):
        skin(bm, lower, upper, material)
    cap(bm, rings[0][::-1], material)
    cap(bm, rings[-1], material)


def rounded_rectangle(width: float, height: float, radius: float, corner_steps: int = CORNER_STEPS) -> list[tuple]:
    points = []
    for quarter, (side_y, side_z) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        centre_y, centre_z = side_y * (width / 2 - radius), side_z * (height / 2 - radius)
        for step in range(corner_steps + 1):
            turn = (quarter + step / corner_steps) * math.pi / 2
            points.append((centre_y + radius * math.cos(turn), centre_z + radius * math.sin(turn)))
    return points


def skin(bm: bmesh.types.BMesh, lower: list, upper: list, material: int) -> None:
    """Faces between two rings of points. A ring of a single point gives a fan of triangles."""
    for number in range(max(len(lower), len(upper))):
        corners = [lower[number % len(lower)], lower[(number + 1) % len(lower)],
                   upper[(number + 1) % len(upper)], upper[number % len(upper)]]
        distinct = [corner for index, corner in enumerate(corners) if corner not in corners[:index]]
        if len(distinct) >= 3:
            add_face(bm, distinct, material)


def cap(bm: bmesh.types.BMesh, points: list, material: int) -> None:
    if len(points) >= 3:
        add_face(bm, points, material)


def add_face(bm: bmesh.types.BMesh, corners: list, material: int) -> None:
    face = bm.faces.new(corners)
    face.material_index = material
    face.smooth = True


def screw(bm: bmesh.types.BMesh, place: Matrix, radius: float = 0.004) -> None:
    """The head of a socket screw standing on its own xy plane, with the hole for the key in its top."""
    height, hole = 0.8 * radius, 0.55 * radius
    turned(bm, place, [(0.0, radius), (height, radius), (height, hole), (0.3 * height, 0.9 * hole), (0.3 * height, 0.0)],
           materials.STEEL, around=12)


def screws_in_a_circle(bm: bmesh.types.BMesh, place: Matrix, circle_radius: float, count: int, radius: float = 0.004) -> None:
    for number in range(count):
        turn = Matrix.Rotation(2 * math.pi * (number + 0.5) / count, 4, "Z")
        screw(bm, place @ turn @ at(circle_radius, 0.0, 0.0), radius)


def cover_plate(bm: bmesh.types.BMesh, place: Matrix, length: float, width: float) -> None:
    """A black cover let into the top of a shell, held by a screw in each corner."""
    beam(bm, place @ at(-length / 2, 0.0, 0.0), [(0.0, width, 0.006, 0.002), (length, width, 0.006, 0.002)], materials.PLASTIC)
    for along in (-1.0, 1.0):
        for across in (-1.0, 1.0):
            screw(bm, place @ at(along * (length / 2 - 0.012), across * (width / 2 - 0.008), 0.003), radius=0.003)


def finish(bm: bmesh.types.BMesh, name: str, scene: bpy.types.Scene, parent: bpy.types.Object) -> bpy.types.Object:
    """The mesh as an object of the scene, hung on its parent, with the robot's materials and rounded edges."""
    round_hard_edges(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for material in materials.palette():
        mesh.materials.append(material)
    part = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(part)
    part.parent = parent
    # Lets the big flat faces decide the shading, so that they stay flat right up to their rounded edges.
    part.modifiers.new("flat faces", "WEIGHTED_NORMAL").keep_sharp = True
    return part


def round_hard_edges(bm: bmesh.types.BMesh) -> None:
    """Rounds every hard edge a little, and notes on the mesh where it did: materials.WORN is 1
    along the middle of each rounded edge and 0 elsewhere, which is where a coating wears through."""
    bm.normal_update()      # faces just made do not know which way they face until asked
    hard = [edge for edge in bm.edges
            if len(edge.link_faces) == 2 and edge.calc_face_angle() > math.radians(HARD_EDGE_DEGREES)]
    rounded = bmesh.ops.bevel(bm, geom=hard, offset=EDGE_ROUNDING, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    on_an_edge = set(rounded["faces"])
    worn = bm.verts.layers.float.new(materials.WORN)
    for vertex in bm.verts:
        vertex[worn] = 1.0 if all(face in on_an_edge for face in vertex.link_faces) else 0.0
    for face in on_an_edge:
        face.smooth = True
