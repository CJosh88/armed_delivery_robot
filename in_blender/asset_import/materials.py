"""
Materials from downloaded texture maps, for Blender 4.5.

    material_from_maps(folder)        PBR material from Poly Haven or ambientCG maps
    repaint(material, colour)         new paint colour on a texture, keeping its dirt and wear
    scale_roughness(material, f)      glossier (sealed floor) or duller version of a material
    add_grime_overlay(material, ...)  mix a grey imperfection map into roughness and colour
    mask_material(mask_image, ...)    flat-coloured decal whose shape is a grey map
    picture_material(png)             a sign, notice or screen picture, shown once
    add_decal(material, ...)          a plane carrying a decal material, just off a surface
    world_scale_uv(obj)               UVs in metres, so that materials tile at their real size

Sizes are metres. Colour maps are sRGB, every other map is Non-Color, normal
maps are the OpenGL kind (Poly Haven "nor_gl", ambientCG "NormalGL").
"""

import math
import re
from pathlib import Path

import bmesh
import bpy
import numpy
from mathutils import Matrix, Vector

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".exr", ".tif", ".tiff"}

# What a texture file is, told from the end of its name. Poly Haven ends in _diff_2k,
# _nor_gl_2k, _rough_2k ...; ambientCG ends in _Color, _NormalGL, _Roughness ...
# Only the end counts: asset names themselves contain words like "metal".
MAP_ENDINGS = {
    "colour": "diff|diffuse|col|color|basecolor|albedo",
    "normal": "nor_gl|normalgl",
    "roughness": "rough|roughness",
    "metallic": "metal|metalness|metallic",
    "height": "disp|displacement|height",
    "opacity": "opacity|alpha|mask",
    "occlusion": "ao|ambientocclusion",
    "packed_arm": "arm",
    "emission": "emission|emissive",
}
MAP_PATTERNS = {role: rf"_({endings})(_\d+k)?$" for role, endings in MAP_ENDINGS.items()}
COLOUR_MAPS = {"colour", "emission"}          # stored as sRGB; every other map is plain numbers


def find_maps(folder: Path) -> dict[str, Path]:
    """The texture maps in a folder (and its textures/ subfolder), by what they are."""
    found = {}
    for path in sorted(Path(folder).rglob("*")):
        if path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        for role, pattern in MAP_PATTERNS.items():
            if re.search(pattern, path.stem.lower()) and role not in found:
                found[role] = path
    return found


def load_image(path: Path, is_colour: bool) -> bpy.types.Image:
    image = bpy.data.images.load(str(path), check_existing=True)
    image.colorspace_settings.name = "sRGB" if is_colour else "Non-Color"
    return image


def socket(sockets, identifier: str):
    """A node socket by identifier; names repeat on the Mix node, identifiers do not."""
    return next(item for item in sockets if item.identifier == identifier)


class MaterialBuilder:
    """Adds nodes to one material, left to right, and keeps the Principled shader at hand."""

    def __init__(self, name: str):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.nodes, self.links = self.material.node_tree.nodes, self.material.node_tree.links
        self.shader = self.nodes["Principled BSDF"]
        self.output = self.nodes["Material Output"]
        self.column = 0

    def node(self, kind: str, **settings):
        node = self.nodes.new(kind)
        self.column += 1
        node.location = (-1400 + 220 * (self.column % 6), 300 - 300 * (self.column // 6))
        for key, value in settings.items():
            setattr(node, key, value)
        return node

    def mapping(self, tile_size_m: float, uv_layer: str = ""):
        """UVs are metres (see world_scale_uv), so one tile covers tile_size_m of surface."""
        coordinates = self.node("ShaderNodeUVMap", uv_map=uv_layer)
        mapping = self.node("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (1 / tile_size_m, 1 / tile_size_m, 1)
        self.links.new(coordinates.outputs["UV"], mapping.inputs["Vector"])
        return mapping

    def texture(self, path: Path, is_colour: bool, mapping, extension: str = "REPEAT"):
        node = self.node("ShaderNodeTexImage", image=load_image(path, is_colour), extension=extension)
        self.links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node


def material_from_maps(folder: Path, name: str = "", tile_size_m: float = 1.0, repeat: bool = True,
                       cutout: bool = False, opacity: float = 1.0, relief: bool = False,
                       leave_out: tuple = ()) -> bpy.types.Material:
    """A Principled material from the maps in folder. tile_size_m is the real width one copy
    of the texture covers. repeat=False shows the picture once (decals). cutout=True lets
    the opacity map make the material see-through (decals, wire mesh), times opacity; leave
    it off for solid surfaces, because ambientCG's painted metals ship an "opacity" map that
    is a wear mask and not a cut-out. relief=True also wires the height map as bump.
    leave_out names kinds of map not to load ("emission", "metallic"...), which saves memory."""
    maps = {role: path for role, path in find_maps(folder).items() if role not in leave_out}
    if "colour" not in maps:
        raise FileNotFoundError(f"no colour map found under {folder}")
    builder = MaterialBuilder(name or Path(folder).name)
    mapping = builder.mapping(tile_size_m)
    shader, links = builder.shader, builder.links
    extension = "REPEAT" if repeat else "CLIP"

    used = []

    def texture(role: str):
        used.append(f"{role}={maps[role].name}")
        return builder.texture(maps[role], role in COLOUR_MAPS, mapping, extension)

    links.new(texture("colour").outputs["Color"], shader.inputs["Base Color"])
    if "roughness" in maps:
        links.new(texture("roughness").outputs["Color"], shader.inputs["Roughness"])
    if "metallic" in maps:
        links.new(texture("metallic").outputs["Color"], shader.inputs["Metallic"])
    if "packed_arm" in maps and "roughness" not in maps:
        channels = builder.node("ShaderNodeSeparateColor")
        links.new(texture("packed_arm").outputs["Color"], channels.inputs["Color"])
        links.new(channels.outputs["Green"], shader.inputs["Roughness"])
        links.new(channels.outputs["Blue"], shader.inputs["Metallic"])
    if "normal" in maps:
        normal = builder.node("ShaderNodeNormalMap")
        links.new(texture("normal").outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    if cutout and "opacity" in maps:
        fade = builder.node("ShaderNodeMath", operation="MULTIPLY")
        fade.inputs[1].default_value = opacity
        links.new(texture("opacity").outputs["Color"], fade.inputs[0])
        links.new(fade.outputs["Value"], shader.inputs["Alpha"])
    if "emission" in maps:
        links.new(texture("emission").outputs["Color"], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 1.0
    if relief and "height" in maps:
        relief_node = builder.node("ShaderNodeDisplacement")
        relief_node.inputs["Scale"].default_value = 0.01
        links.new(texture("height").outputs["Color"], relief_node.inputs["Height"])
        links.new(relief_node.outputs["Displacement"], builder.output.inputs["Displacement"])
        builder.material.displacement_method = "BUMP"
    builder.material["maps_used"] = ", ".join(used)
    return builder.material


def scale_roughness(material: bpy.types.Material, factor: float) -> None:
    """Multiply the roughness map: below 1 for a sealed or polished finish, above 1 for a
    dull one. Scanned concrete floors come matt (about 0.55); a sealed floor that mirrors
    doors and lamps at a low angle wants about 0.25 to 0.35."""
    tree = material.node_tree
    roughness = tree.nodes["Principled BSDF"].inputs["Roughness"]
    scaled = tree.nodes.new("ShaderNodeMath")
    scaled.operation, scaled.use_clamp = "MULTIPLY", True
    scaled.inputs[1].default_value = factor
    tree.links.new(roughness.links[0].from_socket, scaled.inputs[0])
    tree.links.new(scaled.outputs["Value"], roughness)


def mean_luminance(image: bpy.types.Image) -> float:
    """Average scene-linear brightness of an 8-bit sRGB picture, from a sample of its pixels."""
    values = numpy.empty(len(image.pixels), dtype=numpy.float32)
    image.pixels.foreach_get(values)
    encoded = values.reshape(-1, image.channels)[::17, :3]
    linear = numpy.where(encoded <= 0.04045, encoded / 12.92, ((encoded + 0.055) / 1.055) ** 2.4)
    return float((linear @ numpy.array([0.2126, 0.7152, 0.0722], dtype=numpy.float32)).mean())


def repaint(material: bpy.types.Material, colour: tuple[float, float, float], keep_pattern: float = 1.0) -> None:
    """Give a textured material a new paint colour: its hue goes and its average becomes
    colour (scene-linear RGB). keep_pattern is how much of its light-and-dark pattern (dirt,
    wear, joints, speckle) stays: 1 all of it, 0 a flat coat."""
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    source = shader.inputs["Base Color"].links[0].from_socket
    brightness = tree.nodes.new("ShaderNodeRGBToBW")
    relative = tree.nodes.new("ShaderNodeMath")
    relative.operation = "DIVIDE"
    relative.inputs[1].default_value = mean_luminance(source.node.image)
    pattern = tree.nodes.new("ShaderNodeMix")                    # between an even coat (1) and the full pattern
    socket(pattern.inputs, "Factor_Float").default_value = keep_pattern
    socket(pattern.inputs, "A_Float").default_value = 1.0
    painted = tree.nodes.new("ShaderNodeVectorMath")
    painted.operation = "SCALE"
    painted.inputs[0].default_value = colour
    tree.links.new(source, brightness.inputs["Color"])
    tree.links.new(brightness.outputs["Val"], relative.inputs[0])
    tree.links.new(relative.outputs["Value"], socket(pattern.inputs, "B_Float"))
    tree.links.new(socket(pattern.outputs, "Result_Float"), painted.inputs["Scale"])
    tree.links.new(painted.outputs["Vector"], shader.inputs["Base Color"])


def add_grime_overlay(material: bpy.types.Material, mask_path: Path, tile_size_m: float = 1.0,
                      roughness_gain: float = 0.35, colour: tuple[float, float, float] = (0.35, 0.33, 0.3),
                      colour_amount: float = 0.25, uv_layer: str = "") -> None:
    """Lay a grey imperfection map (ambientCG SurfaceImperfections, Smear, Scratches: use the
    _Opacity or _Color file) over a material: where the map is bright the surface gets
    rougher and is pulled towards colour. Tile it at another size than the base texture, so
    the two repeats never line up."""
    tree = material.node_tree
    nodes, links, shader = tree.nodes, tree.links, tree.nodes["Principled BSDF"]
    coordinates = nodes.new("ShaderNodeUVMap")
    coordinates.uv_map = uv_layer
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1 / tile_size_m, 1 / tile_size_m, 1)
    mask = nodes.new("ShaderNodeTexImage")
    mask.image = load_image(mask_path, is_colour=False)
    links.new(coordinates.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], mask.inputs["Vector"])

    rougher = nodes.new("ShaderNodeMath")
    rougher.operation, rougher.use_clamp = "MULTIPLY_ADD", True
    rougher.inputs[1].default_value = roughness_gain
    links.new(mask.outputs["Color"], rougher.inputs[0])
    roughness_input = shader.inputs["Roughness"]
    if roughness_input.links:
        links.new(roughness_input.links[0].from_socket, rougher.inputs[2])
    else:
        rougher.inputs[2].default_value = roughness_input.default_value
    links.new(rougher.outputs["Value"], roughness_input)

    amount = nodes.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    amount.inputs[1].default_value = colour_amount
    links.new(mask.outputs["Color"], amount.inputs[0])
    dirty = nodes.new("ShaderNodeMix")
    dirty.data_type = "RGBA"
    socket(dirty.inputs, "B_Color").default_value = (*colour, 1.0)
    colour_input = shader.inputs["Base Color"]
    if colour_input.links:
        links.new(colour_input.links[0].from_socket, socket(dirty.inputs, "A_Color"))
    else:
        socket(dirty.inputs, "A_Color").default_value = colour_input.default_value
    links.new(amount.outputs["Value"], socket(dirty.inputs, "Factor_Float"))
    links.new(socket(dirty.outputs, "Result_Color"), colour_input)


def picture_material(path: Path, name: str = "", roughness: float = 0.4, glow: float = 0.0,
                     see_through: bool = False) -> bpy.types.Material:
    """A flat picture (a sign, a notice, a screen) shown once over UV 0..1. glow above 0
    makes it a lit screen; see_through cuts it out with the PNG's own alpha channel."""
    builder = MaterialBuilder(name or Path(path).stem)
    picture = builder.texture(path, True, builder.mapping(1.0), "CLIP")
    builder.links.new(picture.outputs["Color"], builder.shader.inputs["Base Color"])
    builder.shader.inputs["Roughness"].default_value = roughness
    if glow:
        builder.links.new(picture.outputs["Color"], builder.shader.inputs["Emission Color"])
        builder.shader.inputs["Emission Strength"].default_value = glow
    if see_through:
        builder.links.new(picture.outputs["Alpha"], builder.shader.inputs["Alpha"])
    return builder.material


def mask_material(mask_path: Path, name: str, colour: tuple[float, float, float] = (0.02, 0.02, 0.02),
                  roughness: float = 0.6, low: float = 0.4, high: float = 0.7, strength: float = 0.8,
                  repeat: bool = False) -> bpy.types.Material:
    """A decal of one flat colour, visible where a grey map lies between low and high and
    fully there above high. For maps that are a shape and not a picture: a tyre tread height
    map becomes rubber marks, a scratch map becomes pale scratches."""
    builder = MaterialBuilder(name)
    mapping = builder.mapping(1.0)
    mask = builder.texture(mask_path, False, mapping, "REPEAT" if repeat else "CLIP")
    ramp = builder.node("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = low, high
    ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.0, strength
    builder.links.new(mask.outputs["Color"], ramp.inputs["Value"])
    builder.links.new(ramp.outputs["Result"], builder.shader.inputs["Alpha"])
    builder.shader.inputs["Base Color"].default_value = (*colour, 1.0)
    builder.shader.inputs["Roughness"].default_value = roughness
    return builder.material


def add_decal(material: bpy.types.Material, width_m: float, height_m: float, location: tuple,
              rotation_degrees: tuple = (0.0, 0.0, 0.0), lift_m: float = 0.001,
              name: str = "decal") -> bpy.types.Object:
    """A plane width_m x height_m showing the material once (UV 0..1). Unrotated it lies on
    the floor facing up; (90, 0, yaw) stands it against a wall, facing -Y when yaw is 0.
    It is lifted lift_m along its normal and throws no shadow."""
    half_w, half_h = width_m / 2, height_m / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-half_w, -half_h, 0), (half_w, -half_h, 0), (half_w, half_h, 0), (-half_w, half_h, 0)],
                     [], [(0, 1, 2, 3)])
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(uv_layer.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop.uv = uv
    mesh.materials.append(material)
    decal = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(decal)
    decal.rotation_euler = [math.radians(angle) for angle in rotation_degrees]
    bpy.context.view_layer.update()
    decal.location = Vector(location) + decal.matrix_world.to_3x3() @ Vector((0, 0, lift_m))
    decal.visible_shadow = False
    return decal


def world_scale_uv(obj: bpy.types.Object, placement: Matrix | None = None, uv_layer: str = "UVMap") -> None:
    """Give every face UVs equal to its position in metres, projected along the axis the
    face looks along (a box projection). Walls and floors built from boxes and planes then
    show any material at its real size, and textures run on across neighbours. placement
    is the object's matrix; give it for objects outside the scene, whose matrix_world Blender
    does not keep up to date."""
    mesh = obj.data
    work = bmesh.new()
    work.from_mesh(mesh)
    layer = work.loops.layers.uv.get(uv_layer) or work.loops.layers.uv.new(uv_layer)
    world = placement or obj.matrix_world
    turn = world.to_3x3()
    for face in work.faces:
        normal = (turn @ face.normal).normalized()
        axis = max(range(3), key=lambda index: abs(normal[index]))
        for loop in face.loops:
            x, y, z = world @ loop.vert.co
            loop[layer].uv = {0: (y, z), 1: (x, z), 2: (x, y)}[axis]
    work.to_mesh(mesh)
    work.free()
