"""
The materials of the building. Those that several files share are made once for
a scene, in Surfaces, and handed to the files that build its parts; the others
are made by the functions below when the one file that needs them asks.
"""

import bpy

from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import add_grime_overlay, material_from_maps, repaint
from in_blender.asset_import.node_graph import Graph
from in_blender.warehouse.building import floor_surface, floor_wear, wall_surface
from in_blender.warehouse.building.plan import Plan, Space
from in_blender.warehouse.building.wall_surface import Finish

OFF_WHITE = (0.55, 0.53, 0.47)
HALL_WALLS = Finish("whitewashed_brick", 2.0, upper=OFF_WHITE, lower=(0.085, 0.125, 0.13), keep_pattern=0.6)
# The rooms take these in turn, from the west: an office, a break room, a store.
ROOM_WALLS = [
    Finish("painted_plaster_wall", 2.0, upper=(0.6, 0.6, 0.57), lower=(0.3, 0.35, 0.38), keep_pattern=0.8,
           gloss=0.55, dirt=0.5),
    Finish("painted_plaster_wall", 2.0, upper=(0.62, 0.56, 0.42), keep_pattern=0.8, dirt=0.6),
    Finish("whitewashed_brick", 2.0, upper=OFF_WHITE, keep_pattern=0.75, dirt=1.2),
]
ROOM_FLOOR_PAINTS = [(0.1, 0.13, 0.16), (0.1, 0.15, 0.11), None]
DUST = (0.3, 0.27, 0.23)


class Surfaces:
    def __init__(self, plan: Plan):
        wear = floor_wear.draw(plan)
        self.floors = {space.number: floor_surface.floor(f"floor_{space.number}", plan, wear, floor_paint_of(space))
                       for space in plan.spaces}
        self.walls = {space.number: wall_surface.painted_wall(f"wall_{space.number}", wall_finish_of(space))
                      for space in plan.spaces}
        self.outer_wall = outer_brick()
        self.plinth = plain("plinth", (0.07, 0.07, 0.07), roughness=0.6)
        self.skirting = plain("skirting", (0.1, 0.1, 0.1), roughness=0.4)
        self.threshold = plain("threshold", (0.55, 0.55, 0.55), roughness=0.35, metallic=1.0)
        self.galvanised = galvanised()
        self.steel_paint = dusty(plain("steel_paint", (0.2, 0.21, 0.22), roughness=0.5))
        self.white_metal = dusty(plain("white_metal", (0.7, 0.7, 0.68), roughness=0.4))
        self.black_plastic = plain("black_plastic", (0.02, 0.02, 0.02), roughness=0.45)
        self.grey_plastic = dusty(plain("grey_plastic", (0.45, 0.45, 0.43), roughness=0.5))
        self.red_paint = dusty(plain("red_paint", (0.45, 0.03, 0.02), roughness=0.4))
        self.concrete = plain("kerb_concrete", (0.3, 0.29, 0.27), roughness=0.9)


def wall_finish_of(space: Space) -> Finish:
    return HALL_WALLS if space.is_hall else ROOM_WALLS[(space.number - 1) % len(ROOM_WALLS)]


def is_plastered(space: Space) -> bool:
    """Whether a space is one of the fitted-out rooms, with plastered walls, and not bare brick."""
    return "plaster" in wall_finish_of(space).scan


def floor_paint_of(space: Space) -> tuple | None:
    return None if space.is_hall else ROOM_FLOOR_PAINTS[(space.number - 1) % len(ROOM_FLOOR_PAINTS)]


def plain(name: str, colour: tuple, roughness: float = 0.5, metallic: float = 0.0) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Roughness"].default_value, shader.inputs["Metallic"].default_value = roughness, metallic
    return material


def glowing(name: str, colour: tuple, strength: float) -> bpy.types.Material:
    """A surface that gives off light: a tube, a diffuser, a pane with daylight behind it."""
    material = plain(name, colour, roughness=0.3)
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Color"].default_value = (*colour, 1.0)
    shader.inputs["Emission Strength"].default_value = strength
    return material


def dusty(material: bpy.types.Material, amount: float = 0.7) -> bpy.types.Material:
    """Lays dust on every face of the material that looks upwards, as on any ledge nobody wipes."""
    graph = Graph(material)
    facing_up = graph.xyz(graph.nodes.new("ShaderNodeNewGeometry").outputs["Normal"])[2]
    settled = graph.math("MULTIPLY", graph.above(facing_up, 0.35, 0.9), amount)
    graph.set("Base Color", graph.mix(settled, graph.current("Base Color"), DUST))
    graph.set("Roughness", graph.blend(settled, graph.current("Roughness"), 0.9))
    graph.set("Metallic", graph.blend(settled, graph.current("Metallic"), 0.0))
    return material


def galvanised() -> bpy.types.Material:
    return dusty(material_from_maps(asset_folder("Metal038"), "galvanised", tile_size_m=1.0))


def outer_brick() -> bpy.types.Material:
    """The street face of the walls: old red brick, darkened by rain and traffic dirt towards the ground."""
    material = material_from_maps(asset_folder("brick_wall_006"), "outer_wall", tile_size_m=3.0)
    graph = Graph(material)
    height = graph.xyz(graph.position())[2]
    soot = graph.math("MULTIPLY", graph.below(height, 0.0, 0.9), 0.5)
    graph.set("Base Color", graph.mix(soot, graph.current("Base Color"), (0.05, 0.045, 0.04)))
    return material


def roof_deck() -> bpy.types.Material:
    """Profiled steel sheet seen from below, in the pale liner coat such sheets come with, dulled by years of dust."""
    material = material_from_maps(asset_folder("box_profile_metal_sheet"), "roof_deck", tile_size_m=2.0)
    repaint(material, (0.5, 0.5, 0.47), keep_pattern=0.7)
    dust_map = next(asset_folder("SurfaceImperfections014").glob("*_Opacity.jpg"))
    add_grime_overlay(material, dust_map, 3.1, roughness_gain=0.3, colour=(0.2, 0.18, 0.15), colour_amount=0.5)
    return material


def asphalt() -> bpy.types.Material:
    """The road: scanned asphalt with broad darker and lighter patches, so that its repeat does not show."""
    material = material_from_maps(asset_folder("asphalt_02"), "asphalt", tile_size_m=3.0)
    graph = Graph(material)
    cloud = graph.noise(graph.position(), scale=0.25, detail=3.0)
    graph.set("Base Color", graph.scaled(graph.current("Base Color"), graph.math("MULTIPLY_ADD", cloud, 0.8, 0.6)))
    return material


def pavement() -> bpy.types.Material:
    """Concrete paving slabs with the grey film a town leaves on them."""
    material = material_from_maps(asset_folder("concrete_pavement"), "pavement", tile_size_m=1.8)
    dust_map = next(asset_folder("SurfaceImperfections014").glob("*_Opacity.jpg"))
    add_grime_overlay(material, dust_map, 3.7, roughness_gain=0.2, colour=(0.08, 0.075, 0.07), colour_amount=0.55)
    return material


def hoarding() -> bpy.types.Material:
    """Profiled steel sheet standing on end, in the weathered red it was scanned in: the fence across the road."""
    return material_from_maps(asset_folder("box_profile_metal_sheet"), "hoarding", tile_size_m=2.0)
