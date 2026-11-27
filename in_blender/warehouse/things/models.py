"""
The scanned models that things are made of, each read from its asset folder
once per scene and then placed as often as needed.

    stand(name, parent, ...)        an instance of a model, standing in the parent's frame
    bare(name, material)            a model that comes as geometry only, given a material
    recoloured(name, new, colour)   a model's twin under another paint
    right_half(name, new)           a model too wide for a cell, cut down its middle

A model is known by the name of its asset, or by the name it was given when it
was made from another.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from in_blender.asset_import import models
from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import repaint
from in_blender.warehouse.things import scrubbing

# asset: the file in its folder that holds the model
FILES = {
    "worn_metal_rack": "worn_metal_rack_2k.gltf",
    "cardboard_box_01": "cardboard_box_01_1k.gltf",
    "wooden_crate_01": "wooden_crate_01_1k.gltf",
    "metal_office_desk": "metal_office_desk_2k.gltf",
    "wooden_table_02": "wooden_table_02_1k.gltf",
    "pallet_01": "pallet_01.glb",
    "mug": "mug.glb",
    "computer_screen_01": "computer_screen_01.glb",
    "computer_keyboard_01": "computer_keyboard_01.glb",
}
OWN = "thing: "                 # before every model's name in Blender, to keep these apart from other parts' copies of an asset


def made(name: str) -> bpy.types.Collection | None:
    return bpy.data.collections.get(OWN + name)


def model(name: str) -> bpy.types.Collection:
    """The model of that name. An asset is read, and any writing on it painted out, the first time it is asked for."""
    if made(name) is None:
        scrubbing.scrub(name, models.load_mesh_model(asset_folder(name) / FILES[name], OWN + name))
    return made(name)


def bare(name: str, material: bpy.types.Material) -> None:
    """Makes sure a model that is geometry only is loaded, wearing the given material."""
    if made(name) is None:
        models.set_material(model(name), material)


def recoloured(name: str, new_name: str, colour: tuple, keep_pattern: float) -> None:
    """Makes sure there is a twin of a model in another colour: the same meshes, with copies of their
    materials repainted."""
    if made(new_name) is not None:
        return
    twin = bpy.data.collections.new(OWN + new_name)
    for original in model(name).objects:
        part = original.copy()
        twin.objects.link(part)
        for slot in part.material_slots:
            paint = slot.material.copy()
            repaint(paint, colour, keep_pattern)
            # The mesh is shared with the original, so the new paint belongs to this object alone.
            slot.link = "OBJECT"
            slot.material = paint


def right_half(name: str, new_name: str) -> None:
    """Makes sure there is a model of what another has on the +x side of its middle, the cut closed. Parts
    that lie wholly on the other side are left out. The model's parts must all sit unturned at its origin,
    as Poly Haven's do."""
    if made(new_name) is not None:
        return
    half = bpy.data.collections.new(OWN + new_name)
    for original in model(name).objects:
        mesh = bmesh.new()
        mesh.from_mesh(original.data)
        cut = bmesh.ops.bisect_plane(mesh, geom=mesh.verts[:] + mesh.edges[:] + mesh.faces[:], plane_co=(0.0, 0.0, 0.0),
                                     plane_no=(-1.0, 0.0, 0.0), clear_outer=True)
        bmesh.ops.holes_fill(mesh, edges=[item for item in cut["geom_cut"] if isinstance(item, bmesh.types.BMEdge)])
        if mesh.faces:
            # A new object, not a copy: a copy would go on reporting the size of the whole.
            kept = bpy.data.meshes.new(original.data.name + " half")
            mesh.to_mesh(kept)
            for material in original.data.materials:
                kept.materials.append(material)
            half.objects.link(bpy.data.objects.new(original.name + " half", kept))
        mesh.free()


def size_of(name: str) -> Vector:
    low, high = models.bounds(model(name))
    return high - low


def stand(name: str, parent: bpy.types.Object, x: float = 0.0, y: float = 0.0, z: float = 0.0,
          turn_degrees: float = 0.0, scale: tuple | float = 1.0) -> bpy.types.Object:
    """An instance of the model upright in the parent's frame: the middle of its footprint at (x, y), its
    lowest point at z, turned about the vertical. scale is one number or one per axis of the model."""
    factors = Vector((scale,) * 3 if isinstance(scale, (int, float)) else scale)
    low, high = models.bounds(model(name))
    foot = Vector(((low.x + high.x) / 2 * factors.x, (low.y + high.y) / 2 * factors.y, low.z * factors.z))
    turned_foot = Matrix.Rotation(math.radians(turn_degrees), 3, "Z") @ foot
    instance = models.place(model(name), Vector((x, y, z)) - turned_foot, (0.0, 0.0, turn_degrees))
    instance.scale = factors
    instance.parent = parent
    return instance
