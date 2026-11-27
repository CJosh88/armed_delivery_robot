"""
Which faces of an avatar are what. The library gives each avatar a body, a
head and perhaps a helmet, each with one set of texture maps; but skin, cloth
and shoe leather share the body's maps, and the face shares the head's with
the eyes and the inside of the mouth. Here every face is moved to a material
slot of its own kind, so that each kind can get its own material over the same
maps (materials.py).

Faces are told apart one island of the texture layout at a time, by the bones
that move the island: fingers mean bare skin, feet and nothing else mean a
shoe, an eye bone means an eyeball.
"""

from collections import Counter
from typing import NamedTuple

import bpy
from bpy_extras.mesh_utils import mesh_linked_uv_islands

FACE, SKIN, EYES, MOUTH, CLOTH, FOOTWEAR, HELMET = "face", "skin", "eyes", "mouth", "cloth", "footwear", "helmet"


class Surface(NamedTuple):
    kind: str           # one of the names above
    maps: str           # the library's name of the texture maps it is drawn from, for example "m107_body"


def sort_out(body: bpy.types.Object) -> list[Surface]:
    """Gives the mesh one material slot per kind of surface, still empty, and returns what each slot is."""
    mesh = body.data
    maps = [slot.material.name for slot in body.material_slots]
    islands = mesh_linked_uv_islands(mesh)
    largest = {name: max(len(island) for island in islands if mesh.polygons[island[0]].material_index == index)
               for index, name in enumerate(maps)}
    strongest = strongest_bones(body)
    found = []
    for island in islands:
        name = maps[mesh.polygons[island[0]].material_index]
        bones = Counter(strongest[vertex] for face in island for vertex in mesh.polygons[face].vertices)
        found.append(Surface(kind_of(name, bones, len(island) == largest[name]), name))
    surfaces = list(dict.fromkeys(found))
    mesh.materials.clear()                  # this also puts every face back into slot 0
    for surface in surfaces:
        mesh.materials.append(None)
    for island, surface in zip(islands, found):
        for face in island:
            mesh.polygons[face].material_index = surfaces.index(surface)
    return surfaces


def strongest_bones(body: bpy.types.Object) -> list[str]:
    """For every vertex, the name of the bone that moves it most."""
    names = [group.name for group in body.vertex_groups]
    return [names[max(vertex.groups, key=lambda group: group.weight).group] for vertex in body.data.vertices]


def kind_of(maps: str, bones: Counter, is_largest: bool) -> str:
    """What an island is, from the maps it is drawn on (..._body, ..._head, ..._helmet) and the bones that move it."""
    if maps.endswith("_helmet"):
        return HELMET
    if maps.endswith("_head"):
        if all(bone.endswith("Eye") for bone in bones):
            return EYES
        # The head's maps hold one large island, the face with hair and neck, and small ones for teeth, gums and tongue.
        return FACE if is_largest else MOUTH
    if any("Finger" in bone for bone in bones):
        return SKIN
    if all(bone.endswith(("Foot", "Toe0")) for bone in bones):
        return FOOTWEAR
    return CLOTH
