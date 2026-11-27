"""
Building pieces out of plain shapes. A Parts object collects boxes, tubes,
plates and extruded profiles, all given in scene metres, and turns them into one
mesh object whose textures lie at their real size. When everything is built,
join_parts makes a single object of the lot.
"""

import math

import bmesh
import bpy
from mathutils import Vector

from in_blender.asset_import.materials import world_scale_uv

COLLECTION_NAME = "building"
SMOOTH_UP_TO_DEGREES = 40.0     # neighbouring faces meeting flatter than this are shaded as one curved surface


def building_collection() -> bpy.types.Collection:
    """The collection every object of the building goes into, made on first use."""
    scene = bpy.context.scene
    if COLLECTION_NAME not in scene.collection.children:
        scene.collection.children.link(bpy.data.collections.new(COLLECTION_NAME))
    return scene.collection.children[COLLECTION_NAME]


def across_and_up(direction: Vector, up: Vector) -> tuple[Vector, Vector]:
    """The two axes of a bar's cross-section: across (to the left for someone looking along
    direction with up overhead) and upward. An upright bar has across to the east."""
    across = up.cross(direction)
    if across.length < 1e-6:
        across = Vector((1.0, 0.0, 0.0))
    across.normalize()
    return across, direction.cross(across).normalized()


class Parts:
    def __init__(self):
        self.vertices, self.faces = [], []

    def face(self, *corners) -> None:
        """A flat face through the corners, which go anticlockwise as seen from its front."""
        start = len(self.vertices)
        self.vertices += [tuple(corner) for corner in corners]
        self.faces.append(tuple(range(start, start + len(corners))))

    def level(self, west: float, south: float, east: float, north: float, height: float, faces_up: bool = True) -> None:
        """A level rectangle: a piece of floor or ground, or of ceiling when it faces down."""
        corners = [(west, south, height), (east, south, height), (east, north, height), (west, north, height)]
        self.face(*(corners if faces_up else reversed(corners)))

    def box(self, corner: tuple, opposite: tuple) -> None:
        """A box between two opposite corners, given in either order."""
        (x0, x1), (y0, y1), (z0, z1) = (sorted(pair) for pair in zip(corner, opposite))
        self.face((x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))
        self.face((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))
        self.face((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
        self.face((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))
        self.face((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))
        self.face((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))

    def profile(self, outline: list[tuple[float, float]], start: tuple, end: tuple, up: tuple = (0.0, 0.0, 1.0)) -> None:
        """A bar from start to end whose cross-section is outline: (across, up) points going
        anticlockwise, across being to the left for someone looking from start to end."""
        start, end = Vector(start), Vector(end)
        across, upward = across_and_up((end - start).normalized(), Vector(up))
        near = [start + across * a + upward * u for a, u in outline]
        far = [end + across * a + upward * u for a, u in outline]
        count = len(outline)
        for index in range(count):
            following = (index + 1) % count
            self.face(near[index], near[following], far[following], far[index])
        self.face(*reversed(near))
        self.face(*far)

    def tube(self, start: tuple, end: tuple, radius: float, sides: int = 12) -> None:
        """A round bar from start to end."""
        ring = [(radius * math.cos(2 * math.pi * step / sides), radius * math.sin(2 * math.pi * step / sides))
                for step in range(sides)]
        self.profile(ring, start, end)

    def build(self, name: str, material: bpy.types.Material, smooth: bool = False,
              bevel_m: float = 0.0) -> bpy.types.Object:
        """The collected shapes as one object. smooth rounds off the facets of tubes; bevel_m
        breaks every sharp edge by that width, which is what makes an edge catch the light."""
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.materials.append(material)
        if smooth:
            mesh.shade_smooth()
            mesh.set_sharp_from_angle(angle=math.radians(SMOOTH_UP_TO_DEGREES))
        item = bpy.data.objects.new(name, mesh)
        building_collection().objects.link(item)
        world_scale_uv(item)
        if bevel_m:
            add_bevel(item, bevel_m)
        return item


def add_bevel(item: bpy.types.Object, width_m: float) -> None:
    """Welds the faces that share corners and rounds the edges where they meet at an angle."""
    weld = item.modifiers.new("weld", "WELD")
    weld.merge_threshold = 0.0005
    bevel = item.modifiers.new("bevel", "BEVEL")
    bevel.width, bevel.segments = width_m, 2
    bevel.limit_method, bevel.angle_limit = "ANGLE", math.radians(30.0)


def join_parts(name: str) -> bpy.types.Object:
    """Makes one object of every object built so far, bevels worked in. Cycles then has one
    mesh to prepare where there were dozens, which it does again whenever the scene is touched."""
    collection = building_collection()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    joined, materials = bmesh.new(), []
    for item in list(collection.objects):
        material = item.data.materials[0]
        if material not in materials:
            materials.append(material)
        shaped = item.evaluated_get(depsgraph)
        faces_before = len(joined.faces)
        joined.from_mesh(shaped.to_mesh())
        shaped.to_mesh_clear()
        joined.faces.ensure_lookup_table()
        for face in joined.faces[faces_before:]:
            face.material_index = materials.index(material)
        bpy.data.meshes.remove(item.data)       # takes the object with it
    mesh = bpy.data.meshes.new(name)
    joined.to_mesh(mesh)
    joined.free()
    for material in materials:
        mesh.materials.append(material)
    whole = bpy.data.objects.new(name, mesh)
    collection.objects.link(whole)
    return whole
