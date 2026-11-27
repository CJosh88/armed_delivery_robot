"""
The few solids that the built things are made of: boxes, round bars, plates with
rounded corners, flat rims. A Shape collects them in one mesh, each in its own
material; finish() turns it into an object whose hard edges are rounded a
little, because a perfectly sharp edge never catches the light, and whose UVs
are metres, so that scanned materials show at their real size.

Sizes are metres in the frame of the object being made.
"""

import math

import bmesh
import bpy
from mathutils import Vector

ROUNDING = 0.002                # how far a hard edge is rounded off, unless a shape asks otherwise
HARD_EDGE_DEGREES = 40.0
MERGE_WITHIN = 0.00001          # points closer than this are one point
CORNER_STEPS = 6                # straight pieces in a rounded corner
BAR_SIDES = 20


class Shape:
    def __init__(self, name: str):
        self.name = name
        self.mesh = bmesh.new()
        self.materials: list[bpy.types.Material] = []
        self.corners = []           # the points of faces made one by one, which are joined up when the shape is finished

    def slot(self, material: bpy.types.Material) -> int:
        if material not in self.materials:
            self.materials.append(material)
        return self.materials.index(material)

    def face(self, points: list, material: bpy.types.Material, smooth: bool = False) -> None:
        """One flat face through points given anticlockwise as seen from outside."""
        corners = [self.mesh.verts.new(point) for point in points]
        self.corners += corners
        face = self.mesh.faces.new(corners)
        face.material_index, face.smooth = self.slot(material), smooth

    def box(self, centre: tuple, size: tuple, material: bpy.types.Material) -> None:
        made = bmesh.ops.create_cube(self.mesh, size=1.0)["verts"]
        bmesh.ops.scale(self.mesh, vec=size, verts=made)
        bmesh.ops.translate(self.mesh, vec=centre, verts=made)
        self.paint(made, material, smooth=False)

    def bar(self, start: tuple, end: tuple, radius: float, material: bpy.types.Material,
            end_radius: float | None = None, sides: int = BAR_SIDES) -> None:
        """A round bar from start to end; with end_radius it tapers, like a cone or a knob."""
        along = Vector(end) - Vector(start)
        made = bmesh.ops.create_cone(self.mesh, cap_ends=True, segments=sides, radius1=radius,
                                     radius2=radius if end_radius is None else end_radius, depth=along.length)["verts"]
        turn = Vector((0.0, 0.0, 1.0)).rotation_difference(along).to_matrix()
        bmesh.ops.rotate(self.mesh, cent=(0.0, 0.0, 0.0), matrix=turn, verts=made)
        bmesh.ops.translate(self.mesh, vec=(Vector(start) + Vector(end)) / 2, verts=made)
        self.paint(made, material, smooth=True)

    def paint(self, verts: list, material: bpy.types.Material, smooth: bool) -> None:
        index = self.slot(material)
        for face in {face for vert in verts for face in vert.link_faces}:
            face.material_index = index
            # The flat ends of a bar stay flat: only its long faces are shaded round.
            face.smooth = smooth and len(face.verts) == 4

    def plate(self, centre: tuple, width: float, height: float, thickness: float, corner: float,
              material: bpy.types.Material) -> None:
        """A plate standing upright with rounded corners, its broad faces looking along -y and +y."""
        x, y, z = centre
        outline = rounded_rectangle(width, height, corner)
        front = [(x + u, y - thickness / 2, z + v) for u, v in outline]
        back = [(x + u, y + thickness / 2, z + v) for u, v in outline]
        self.face(front, material)
        self.face(back[::-1], material)
        for index in range(len(outline)):
            following = (index + 1) % len(outline)
            self.face([front[following], front[index], back[index], back[following]], material, smooth=corner > 0)

    def sheet(self, centre: tuple, width: float, height: float, material: bpy.types.Material) -> None:
        """An upright rectangle without thickness, looking along -y: a sheet of paper."""
        x, y, z = centre
        self.face([(x + u, y, z + v) for u, v in rounded_rectangle(width, height, 0.0)], material)

    def rim(self, centre: tuple, width: float, height: float, corner: float, line: float,
            material: bpy.types.Material) -> None:
        """A flat band of the given line width just inside an upright rounded rectangle, looking along -y:
        the printed border of a sign."""
        x, y, z = centre
        outer = rounded_rectangle(width, height, corner)
        # The inner corner keeps a trace of rounding, so that both outlines have the same number of points.
        inner = rounded_rectangle(width - 2 * line, height - 2 * line, max(corner - line, line / 100))
        for index in range(len(outer)):
            following = (index + 1) % len(outer)
            corners = [outer[index], outer[following], inner[following], inner[index]]
            self.face([(x + u, y, z + v) for u, v in corners], material)

    def panel_with_opening(self, centre: tuple, size: tuple, opening_centre: tuple, opening_size: tuple,
                           material: bpy.types.Material) -> None:
        """An upright panel (size: width, thickness, height) with a rectangular opening right through it, the
        opening given by its middle (x, z) and its width and height. One piece, so no joint shows on its faces."""
        x, y, z = centre
        outer = [(x + u, z + v) for u, v in rounded_rectangle(size[0], size[2], 0.0)]
        inner = [(opening_centre[0] + u, opening_centre[1] + v) for u, v in rounded_rectangle(*opening_size, 0.0)]
        front, back = y - size[1] / 2, y + size[1] / 2
        for index in range(4):
            following = (index + 1) % 4
            (a, b), (c, d) = (outer[index], outer[following]), (inner[index], inner[following])
            self.face([(a[0], front, a[1]), (b[0], front, b[1]), (d[0], front, d[1]), (c[0], front, c[1])], material)
            self.face([(c[0], back, c[1]), (d[0], back, d[1]), (b[0], back, b[1]), (a[0], back, a[1])], material)
            self.face([(b[0], front, b[1]), (a[0], front, a[1]), (a[0], back, a[1]), (b[0], back, b[1])], material)
            self.face([(c[0], front, c[1]), (d[0], front, d[1]), (d[0], back, d[1]), (c[0], back, c[1])], material)

    def frame(self, centre: tuple, width: float, height: float, bar: float, depth: float,
              material: bpy.types.Material) -> None:
        """Four bars round an upright rectangle of the given outer size: a picture frame, a window bead."""
        x, y, z = centre
        for side in (-1, 1):
            self.box((x + side * (width - bar) / 2, y, z), (bar, depth, height), material)
            self.box((x, y, z + side * (height - bar) / 2), (width - 2 * bar, depth, bar), material)

    def finish(self, parent: bpy.types.Object, rounding: float = ROUNDING) -> bpy.types.Object:
        """The collected mesh as an object hung on parent, at the parent's own origin."""
        # Faces made one by one share no corners, and so no edges to round, until their corners are merged.
        bmesh.ops.remove_doubles(self.mesh, verts=self.corners, dist=MERGE_WITHIN)
        if rounding:
            round_hard_edges(self.mesh, rounding)
        metre_uvs(self.mesh)
        mesh = bpy.data.meshes.new(self.name)
        self.mesh.to_mesh(mesh)
        self.mesh.free()
        for material in self.materials:
            mesh.materials.append(material)
        part = bpy.data.objects.new(self.name, mesh)
        for collection in parent.users_collection:
            collection.objects.link(part)
        part.parent = parent
        return part


def rounded_rectangle(width: float, height: float, corner: float) -> list[tuple]:
    """Points round a rectangle centred on the origin, each corner an arc. They go anticlockwise for
    someone looking along +y with x to the right and z up, which is how a face looking along -y wants them."""
    if corner <= 0:
        return [(width / 2, height / 2), (-width / 2, height / 2), (-width / 2, -height / 2), (width / 2, -height / 2)]
    points = []
    for quarter, (side_u, side_v) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        centre_u, centre_v = side_u * (width / 2 - corner), side_v * (height / 2 - corner)
        for step in range(CORNER_STEPS + 1):
            turn = (quarter + step / CORNER_STEPS) * math.pi / 2
            points.append((centre_u + corner * math.cos(turn), centre_v + corner * math.sin(turn)))
    return points


def round_hard_edges(mesh: bmesh.types.BMesh, rounding: float) -> None:
    mesh.normal_update()
    hard = [edge for edge in mesh.edges
            if len(edge.link_faces) == 2 and edge.calc_face_angle() > math.radians(HARD_EDGE_DEGREES)]
    rounded = bmesh.ops.bevel(mesh, geom=hard, offset=rounding, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    for face in rounded["faces"]:
        face.smooth = True


def metre_uvs(mesh: bmesh.types.BMesh) -> None:
    """UVs equal to each face's own position in metres, seen along the axis the face looks along."""
    mesh.normal_update()
    layer = mesh.loops.layers.uv.verify()
    for face in mesh.faces:
        axis = max(range(3), key=lambda index: abs(face.normal[index]))
        for loop in face.loops:
            x, y, z = loop.vert.co
            loop[layer].uv = {0: (y, z), 1: (x, z), 2: (x, y)}[axis]
