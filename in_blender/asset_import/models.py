"""
Models for Blender 4.5: Poly Haven .blend files (with their own materials) and
bare meshes from The Base Mesh (glb, fbx, obj).

    load_blend_model(blend)     a Poly Haven model, as a collection kept outside the scene
    load_mesh_model(path)       a bare mesh, the same way
    place(model, ...)           show a model in the scene as an instance (cheap to repeat)
    place_on(model, x, y, z)    the same, standing on a surface with its footprint centred
    show_objects(model)         put the model's real objects into the scene, to move parts
    remove_pieces_below(model)  cut away a low unconnected part, such as a floor stand
    remove_material(model, name)    cut away what has a material of its own, such as a paper tag
    use_8_bit_pictures(model)   swap a prop's 16-bit data pictures for 8-bit copies, to save GPU memory
    bounds(model)               lowest and highest corner in the model's own space

A model is loaded once and placed many times. Sizes are metres, Z is up. Run
Blender with --disable-autoexec: a .blend is data, nothing inside it may run.
"""

import math
import re
from pathlib import Path

import bmesh
import bpy
import numpy
from mathutils import Matrix, Vector


def asset_name_of(blend_path: Path) -> str:
    """hand_truck_1k.blend -> hand_truck"""
    return re.sub(r"_\d+k$", "", Path(blend_path).stem)


def load_blend_model(blend_path: Path) -> bpy.types.Collection:
    """Append a Poly Haven model. Its objects are in a collection named after the asset;
    the file's other collections (rig widgets, leftovers) stay behind. Textures are found
    through the file's //textures/ folder, which must sit beside the .blend."""
    name = asset_name_of(blend_path)
    with bpy.data.libraries.load(str(blend_path), link=False) as (source, target):
        if name not in source.collections:
            raise KeyError(f"{blend_path} has no collection {name!r}, only {list(source.collections)}")
        target.collections = [name]
    return target.collections[0]


def load_mesh_model(path: Path, name: str = "") -> bpy.types.Collection:
    """Import a glb, gltf, fbx or obj file and gather what arrived in a new collection
    outside the scene."""
    path = Path(path)
    importers = {
        ".glb": lambda: bpy.ops.import_scene.gltf(filepath=str(path)),
        ".gltf": lambda: bpy.ops.import_scene.gltf(filepath=str(path)),
        ".fbx": lambda: bpy.ops.import_scene.fbx(filepath=str(path)),
        ".obj": lambda: bpy.ops.wm.obj_import(filepath=str(path)),
    }
    before = set(bpy.data.objects)
    importers[path.suffix.lower()]()
    model = bpy.data.collections.new(name or path.stem)
    for obj in [obj for obj in bpy.data.objects if obj not in before]:
        for owner in list(obj.users_collection):
            owner.objects.unlink(obj)
        model.objects.link(obj)
    return model


def meshes_in(model: bpy.types.Collection) -> list[bpy.types.Object]:
    """The model's meshes that have faces. Rigged Poly Haven models also carry wire-only
    control shapes for their bones, which never render and must not count towards the size."""
    return [obj for obj in model.all_objects if obj.type == "MESH" and obj.data.polygons]


def model_matrix(obj: bpy.types.Object) -> Matrix:
    """Where an object sits inside its model. Worked out from the parents, because objects
    outside the scene are not kept up to date by Blender."""
    if obj.parent is None:
        return obj.matrix_basis.copy()
    return model_matrix(obj.parent) @ obj.matrix_parent_inverse @ obj.matrix_basis


def points_of(obj: bpy.types.Object) -> numpy.ndarray:
    """The mesh's vertices in the model's own space, one row each."""
    own = numpy.empty(len(obj.data.vertices) * 3, dtype=numpy.float32)
    obj.data.vertices.foreach_get("co", own)
    matrix = numpy.array(model_matrix(obj), dtype=numpy.float32)
    return own.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3]


def bounds(model: bpy.types.Collection) -> tuple[Vector, Vector]:
    """Lowest and highest corner of all meshes, in the model's own space (before placing).
    Measured on the vertices themselves, so it is right after pieces have been cut away."""
    points = numpy.concatenate([points_of(obj) for obj in meshes_in(model)])
    return Vector(points.min(axis=0)), Vector(points.max(axis=0))


def place(model: bpy.types.Collection, location: tuple = (0.0, 0.0, 0.0),
          rotation_degrees: tuple = (0.0, 0.0, 0.0), scale: float = 1.0, name: str = "") -> bpy.types.Object:
    """Show the model in the scene: an empty that instances the collection. The model's
    own origin goes to location (Poly Haven puts it on the floor under the model, or on
    the mounting face of wall and ceiling fittings)."""
    instance = bpy.data.objects.new(name or model.name, None)
    instance.instance_type, instance.instance_collection = "COLLECTION", model
    instance.location = location
    instance.rotation_euler = [math.radians(angle) for angle in rotation_degrees]
    instance.scale = (scale, scale, scale)
    bpy.context.scene.collection.objects.link(instance)
    return instance


def place_on(model: bpy.types.Collection, x: float, y: float, surface_z: float = 0.0,
             turn_degrees: float = 0.0, scale: float = 1.0, name: str = "") -> bpy.types.Object:
    """Place the model upright, turned about the vertical, with the centre of its footprint
    at (x, y) and its lowest point on surface_z."""
    low, high = bounds(model)
    foot = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z)) * scale
    turned_foot = Matrix.Rotation(math.radians(turn_degrees), 3, "Z") @ foot
    return place(model, Vector((x, y, surface_z)) - turned_foot, (0.0, 0.0, turn_degrees), scale, name)


def top_of(instance: bpy.types.Object) -> float:
    """World height of the top of an upright instance, to stack the next thing on it."""
    return instance.location.z + bounds(instance.instance_collection)[1].z * instance.scale.z


def show_objects(model: bpy.types.Collection) -> list[bpy.types.Object]:
    """Put the model's real objects into the scene where the file has them, for models
    whose parts must move on their own (a door, a drawer, a bat in a hand)."""
    bpy.context.scene.collection.children.link(model)
    return list(model.all_objects)


def loose_pieces(work: bmesh.types.BMesh) -> list[list]:
    """The mesh's vertices, grouped into pieces that share no edge with each other."""
    unseen, pieces = set(work.verts), []
    while unseen:
        piece, frontier = [], [unseen.pop()]
        while frontier:
            vertex = frontier.pop()
            piece.append(vertex)
            for edge in vertex.link_edges:
                other = edge.other_vert(vertex)
                if other in unseen:
                    unseen.remove(other)
                    frontier.append(other)
        pieces.append(piece)
    return pieces


def remove_pieces_below(model: bpy.types.Collection, height_m: float) -> int:
    """Delete every unconnected piece of the model's meshes that lies wholly below height_m
    (in the mesh's own space), and return how many went. Takes the floor stand off Poly
    Haven's fire extinguisher: remove_pieces_below(model, 0.15)."""
    removed = 0
    for obj in meshes_in(model):
        work = bmesh.new()
        work.from_mesh(obj.data)
        low_pieces = [piece for piece in loose_pieces(work) if max(vertex.co.z for vertex in piece) < height_m]
        bmesh.ops.delete(work, geom=[vertex for piece in low_pieces for vertex in piece], context="VERTS")
        work.to_mesh(obj.data)
        work.free()
        removed += len(low_pieces)
    return removed


def remove_material(model: bpy.types.Collection, name_part: str) -> int:
    """Delete every face that uses a material whose name contains name_part, and the material's
    slot with them, so that its pictures are not loaded. Returns how many faces went. Takes a
    hanging paper tag or a sticker off a model that has it as a material of its own."""
    removed = 0
    for obj in meshes_in(model):
        unwanted = [index for index, slot in enumerate(obj.material_slots)
                    if slot.material and name_part in slot.material.name]
        work = bmesh.new()
        work.from_mesh(obj.data)
        faces = [face for face in work.faces if face.material_index in unwanted]
        bmesh.ops.delete(work, geom=faces, context="FACES")
        work.to_mesh(obj.data)
        work.free()
        for index in reversed(unwanted):
            obj.data.materials.pop(index=index)
        removed += len(faces)
    return removed


def use_8_bit_pictures(model: bpy.types.Collection) -> int:
    """Swap the model's 16-bit and float data pictures (normals, roughness, metal, opacity) for
    8-bit copies kept in memory, and return how many were swapped. A small prop does not need
    the precision, and each such picture takes four times the memory on the GPU."""
    copies = {}
    for material in materials_of(model):
        for node in material.node_tree.nodes if material.use_nodes else []:
            if node.type != "TEX_IMAGE" or not node.image or not node.image.is_float:
                continue
            if node.image.colorspace_settings.name != "Non-Color":
                continue        # a float colour picture is held scene-linear; copying it would need encoding
            if node.image not in copies:
                copies[node.image] = copy_as_8_bit(node.image)
            node.image = copies[node.image]
    return len(copies)


def copy_as_8_bit(image: bpy.types.Image) -> bpy.types.Image:
    width, height = image.size
    values = numpy.empty(width * height * image.channels, dtype=numpy.float32)
    image.pixels.foreach_get(values)
    rgba = numpy.ones((width * height, 4), dtype=numpy.float32)
    rgba[:, :image.channels] = values.reshape(-1, image.channels)
    copy = bpy.data.images.new(f"{image.name}_8bit", width, height, alpha=True)
    copy.colorspace_settings.name = "Non-Color"
    copy.alpha_mode = "CHANNEL_PACKED"
    copy.pixels.foreach_set(numpy.clip(rgba, 0.0, 1.0).ravel())
    return copy


def set_material(model: bpy.types.Collection, material: bpy.types.Material) -> None:
    for obj in meshes_in(model):
        obj.data.materials.clear()
        obj.data.materials.append(material)


def materials_of(model: bpy.types.Collection) -> list[bpy.types.Material]:
    found = {slot.material for obj in meshes_in(model) for slot in obj.material_slots if slot.material}
    return sorted(found, key=lambda material: material.name)


def set_emission(model: bpy.types.Collection, strength: float) -> list[str]:
    """Switch on every material of the model that has an emission picture wired (the tubes
    of a lamp ship dark, with strength 0). Returns the names of the materials changed."""
    changed = []
    for material in materials_of(model):
        for node in material.node_tree.nodes if material.use_nodes else []:
            if node.type == "BSDF_PRINCIPLED" and node.inputs["Emission Color"].links:
                node.inputs["Emission Strength"].default_value = strength
                changed.append(material.name)
    return changed


def missing_textures(model: bpy.types.Collection) -> list[str]:
    """Image files that the model's materials point at but that are not on disk."""
    missing = set()
    for material in materials_of(model):
        for node in material.node_tree.nodes if material.use_nodes else []:
            if node.type == "TEX_IMAGE" and node.image and node.image.source == "FILE":
                if not Path(bpy.path.abspath(node.image.filepath)).exists():
                    missing.add(node.image.filepath)
    return sorted(missing)


def triangle_count(model: bpy.types.Collection) -> int:
    return sum(len(polygon.vertices) - 2 for obj in meshes_in(model) for polygon in obj.data.polygons)
