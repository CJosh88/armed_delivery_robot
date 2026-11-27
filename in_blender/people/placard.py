"""
The protester's sign: a board of painted plywood nailed to a square wooden
stick, with his slogan on both faces in the lettering of the warehouse's signs.

To everything that moves the people it is the attacker's bat: it is held where
the bat is held, swung with the bat's recorded swings and dropped as the bat is
dropped (in_blender/acting). So, like the bat, its own origin is where a hand
holds it and its +Z runs up the stick. The board faces along +X, the way the
knuckles of the fist point, and begins above where the bat's barrel ends.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from in_blender.people import bat
from in_blender.people.nodes import Nodes
from in_blender.warehouse.things import lettering

STICK_LENGTH, STICK_SIDE = 1.20, 0.028
HELD_AT = bat.HELD_AT           # metres from the stick's lower end to the middle of the hand that holds it
BOARD_WIDTH, BOARD_HEIGHT, BOARD_THICKNESS = 0.66, 0.48, 0.006
BOARD_TOP = STICK_LENGTH - HELD_AT + 0.02       # above the hand: the board stands a little over the stick's end
TEXT_WIDTH, TEXT_HEIGHT = 0.88, 0.82            # the shares of the board the slogan may fill
INK_LIFT = 0.0005               # the lettering stands this far off the board, so that it never flickers against it
BOARD_PAINT, INK = (0.80, 0.78, 0.70), (0.012, 0.012, 0.012)
STICK, BOARD, LETTERS = 0, 1, 2  # the material slots


class Placard:
    def __init__(self, scene: bpy.types.Scene, slogan: str):
        self.object = bpy.data.objects.new("placard", mesh_of(slogan))
        for material in (bat.wood(), board_paint(), ink()):
            self.object.data.materials.append(material)
        scene.collection.objects.link(self.object)

    def lie(self, position: list[float], yaw_degrees: float, frame: float | None = None) -> None:
        """Flat on the floor on its stick, face up, its middle at [x, y], the board's end pointing along yaw."""
        along = Vector((math.cos(math.radians(yaw_degrees)), math.sin(math.radians(yaw_degrees)), 0.0))
        up = Vector((0.0, 0.0, 1.0))
        turned = Matrix((up, along.cross(up), along)).transposed().to_4x4()
        held_at = Vector((position[0], position[1], STICK_SIDE / 2)) - along * (STICK_LENGTH / 2 - HELD_AT)
        self.object.matrix_world = Matrix.Translation(held_at) @ turned
        if frame is not None:
            self.object.keyframe_insert("location", frame=frame)
            self.object.keyframe_insert("rotation_euler", frame=frame)

    def hide(self, hidden: bool, frame: float | None = None) -> None:
        self.object.hide_render = hidden
        if frame is not None:
            self.object.keyframe_insert("hide_render", frame=frame)


def mesh_of(slogan: str) -> bpy.types.Mesh:
    """Stick, board and lettering as one mesh, the point it is held at at the origin."""
    bm = bmesh.new()
    board_middle = BOARD_TOP - BOARD_HEIGHT / 2
    front, back = STICK_SIDE / 2 + BOARD_THICKNESS, STICK_SIDE / 2
    add_box(bm, (0.0, 0.0, STICK_LENGTH / 2 - HELD_AT), (STICK_SIDE, STICK_SIDE, STICK_LENGTH), STICK)
    add_box(bm, ((front + back) / 2, 0.0, board_middle), (BOARD_THICKNESS, BOARD_WIDTH, BOARD_HEIGHT), BOARD)
    # Read from in front, the writing runs towards +Y; read from behind, towards -Y.
    add_writing(bm, slogan, front + INK_LIFT, board_middle, runs=1.0)
    add_writing(bm, slogan, back - INK_LIFT, board_middle, runs=-1.0)
    mesh = bpy.data.meshes.new("placard")
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def add_box(bm: bmesh.types.BMesh, centre: tuple, size: tuple, slot: int) -> None:
    made = bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(centre) @ Matrix.Diagonal((*size, 1.0)))
    for face in {face for vertex in made["verts"] for face in vertex.link_faces}:
        face.material_index = slot


def add_writing(bm: bmesh.types.BMesh, slogan: str, x: float, middle_height: float, runs: float) -> None:
    """The slogan on one face of the board, as large as the board allows."""
    letters = lettering.outline_mesh(slogan, "slogan")
    left, right, bottom, top = lettering.extent(letters)
    scale = min(TEXT_WIDTH * BOARD_WIDTH / (right - left), TEXT_HEIGHT * BOARD_HEIGHT / (top - bottom))
    for vertex in letters.vertices:
        across, up = vertex.co.x - (left + right) / 2, vertex.co.y - (bottom + top) / 2
        vertex.co = (x, runs * across * scale, middle_height + up * scale)
    already = len(bm.faces)
    bm.from_mesh(letters)
    bpy.data.meshes.remove(letters)
    bm.faces.ensure_lookup_table()
    for face in bm.faces[already:]:
        face.material_index = LETTERS


def board_paint() -> bpy.types.Material:
    """Plywood rolled over with off-white paint, uneven where the roller ran dry."""
    nodes = Nodes("placard board")
    place = nodes.add("ShaderNodeTexCoord").outputs["Object"]
    thin = nodes.spread(nodes.noise(place, 9.0, 4.0, stretch=(1.0, 1.0, 0.2)), 0.35, 0.75, 0.0, 0.35)
    nodes.set(nodes.surface, {"Base Color": nodes.mixed(thin, BOARD_PAINT, (0.55, 0.47, 0.33)), "Roughness": 0.62})
    return nodes.material


def ink() -> bpy.types.Material:
    nodes = Nodes("placard lettering")
    nodes.set(nodes.surface, {"Base Color": (*INK, 1.0), "Roughness": 0.45})
    return nodes.material
