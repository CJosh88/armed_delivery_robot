"""
Writing as geometry: the letters of a text made into a flat mesh, as large as
fits a given rectangle. Being shapes and not a picture, they stay sharp however
close the camera comes and however small they get in the distance.

The font is Barlow Semi Condensed Bold, a sign-maker's sans whose narrow bold
letters come out taller than a wider face would in the same plate.
"""

import bpy

from in_blender.asset_import.assets_folder import asset_folder

FONT = ("barlowsemicondensed", "BarlowSemiCondensed-Bold.ttf")
LINE_PITCH = 0.75               # baseline to baseline, in units of the font's size: about 1.4 capital heights
CAPITAL = "H"


def font() -> bpy.types.VectorFont:
    name, file = FONT
    return bpy.data.fonts.load(str(asset_folder(name) / file), check_existing=True)


def outline_mesh(text: str, name: str) -> bpy.types.Mesh:
    """The text's letters as a mesh lying in its own xy plane at the font's size 1, lines centred on x = 0."""
    curve = bpy.data.curves.new(name, "FONT")
    curve.body, curve.font, curve.align_x, curve.space_line = text, font(), "CENTER", LINE_PITCH
    carrier = bpy.data.objects.new(name, curve)
    mesh = bpy.data.meshes.new_from_object(carrier)
    bpy.data.objects.remove(carrier)
    bpy.data.curves.remove(curve)
    return mesh


def extent(mesh: bpy.types.Mesh) -> tuple[float, float, float, float]:
    """Left, right, bottom and top of a mesh lying in its xy plane."""
    xs, ys = [vertex.co.x for vertex in mesh.vertices], [vertex.co.y for vertex in mesh.vertices]
    return min(xs), max(xs), min(ys), max(ys)


def capital_height() -> float:
    """How tall a capital letter is at the font's size 1."""
    mesh = outline_mesh(CAPITAL, "capital")
    _, _, bottom, top = extent(mesh)
    bpy.data.meshes.remove(mesh)
    return top - bottom


def write(text: str, width: float, height: float, material: bpy.types.Material, parent: bpy.types.Object,
          centre: tuple) -> bpy.types.Object:
    """The text standing upright on parent, read from -y, centred on `centre` and filling a width x height
    rectangle as far as its proportions allow. The object keeps the text it shows under "text", and how tall
    its capitals came out, in metres, under "capital_height"."""
    mesh = outline_mesh(text, "lettering")
    left, right, bottom, top = extent(mesh)
    scale = min(width / (right - left), height / (top - bottom))
    middle_x, middle_y = (left + right) / 2, (bottom + top) / 2
    for vertex in mesh.vertices:
        # From lying flat to standing: the text's own y becomes height.
        vertex.co = ((vertex.co.x - middle_x) * scale, 0.0, (vertex.co.y - middle_y) * scale)
    mesh.materials.append(material)
    letters = bpy.data.objects.new("lettering", mesh)
    for collection in parent.users_collection:
        collection.objects.link(letters)
    letters.parent, letters.location = parent, centre
    letters["text"], letters["capital_height"] = text, capital_height() * scale
    return letters
