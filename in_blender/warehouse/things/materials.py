"""
What the built things are made of. Scanned maps where a surface is seen from
close by (painted sheet steel, brushed steel, plywood, cork), plain shaders for
small parts (plastic, rubber, glass, lamps). Every material is made once per
scene and found again by its name.

Colours are scene-linear RGB; srgb() turns a colour given as on a screen
(0 to 255) into that.
"""

import bpy

from in_blender.asset_import.assets_folder import asset_folder
from in_blender.asset_import.materials import add_grime_overlay, material_from_maps, repaint

OWN = "thing: "                 # before every name, so that no other part's material of the same name is taken for one of these
# Metres of surface one copy of each scanned texture covers.
PAINT_TILE, STEEL_TILE, PLYWOOD_TILE, PLANK_TILE, CORK_TILE, SCUFF_TILE = 2.5, 0.6, 0.5, 1.87, 0.45, 1.1
DUST = (0.3, 0.27, 0.23)


def srgb(red: int, green: int, blue: int) -> tuple[float, float, float]:
    def linear(value: int) -> float:
        share = value / 255.0
        return share / 12.92 if share <= 0.04045 else ((share + 0.055) / 1.055) ** 2.4
    return linear(red), linear(green), linear(blue)


def once(name: str, make) -> bpy.types.Material:
    """The things' material of that name; make(full_name) builds it the first time it is asked for in a scene."""
    return bpy.data.materials.get(OWN + name) or make(OWN + name)


def even(full_name: str, colour: tuple, roughness: float, metallic: float = 0.0, **inputs) -> bpy.types.Material:
    """A new material of one colour. More shader inputs go by keyword, underscores for spaces: Transmission_Weight=1.0."""
    material = bpy.data.materials.new(full_name)
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*colour, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    for key, value in inputs.items():
        shader.inputs[key.replace("_", " ")].default_value = value
    return material


def scuffed(material: bpy.types.Material, amount: float = 1.0) -> bpy.types.Material:
    """Lays the marks of use over a clean material: duller and a little dusty where the map is bright."""
    scuffs = next(asset_folder("SurfaceImperfections013").glob("*_Opacity.jpg"))
    add_grime_overlay(material, scuffs, SCUFF_TILE, roughness_gain=0.3 * amount, colour=DUST, colour_amount=0.25 * amount)
    return material


def dust_on(colour: tuple) -> float:
    """How much scuffing a surface of that colour takes: dust shows far more on dark than on light."""
    return min(1.0, 0.25 + 2.0 * max(colour))


def plain(name: str, colour: tuple, roughness: float = 0.5, metallic: float = 0.0, **inputs) -> bpy.types.Material:
    """A clean material of one colour, for small parts."""
    return once(name, lambda full_name: even(full_name, colour, roughness, metallic, **inputs))


def plastic(name: str, colour: tuple, roughness: float = 0.42) -> bpy.types.Material:
    return once(name, lambda full_name: scuffed(even(full_name, colour, roughness), 0.7 * dust_on(colour)))


def paper(name: str, colour: tuple) -> bpy.types.Material:
    """A sheet of paper: matt, and not quite even in tone."""
    return once(name, lambda full_name: scuffed(even(full_name, colour, roughness=0.78), 0.35))


def painted_steel(name: str, colour: tuple, wear: float = 0.35) -> bpy.types.Material:
    """Sheet steel under a coat of paint in the given colour; wear is how much of the scan's scratches and stains shows."""
    def make(full_name: str) -> bpy.types.Material:
        material = material_from_maps(asset_folder("blue_metal_plate"), full_name, PAINT_TILE)
        repaint(material, colour, keep_pattern=wear)
        return scuffed(material, dust_on(colour))
    return once(name, make)


def scanned(name: str, asset: str, tile: float, scuffs: float = 0.0) -> bpy.types.Material:
    """A material straight from an asset's maps, one copy of them covering `tile` metres."""
    def make(full_name: str) -> bpy.types.Material:
        material = material_from_maps(asset_folder(asset), full_name, tile)
        return scuffed(material, scuffs) if scuffs else material
    return once(name, make)


def brushed_steel() -> bpy.types.Material:
    return scanned("brushed steel", "Metal009", STEEL_TILE, scuffs=0.6)


def plywood() -> bpy.types.Material:
    return scanned("plywood", "plywood", PLYWOOD_TILE, scuffs=1.0)


def planks() -> bpy.types.Material:
    return scanned("planks", "raw_plank_wall", PLANK_TILE)


def cork() -> bpy.types.Material:
    return scanned("cork", "Cork003", CORK_TILE)


def black_plastic() -> bpy.types.Material:
    return plastic("black plastic", (0.012, 0.012, 0.013))


def rubber() -> bpy.types.Material:
    return plain("rubber", (0.015, 0.015, 0.015), roughness=0.8)


def zinc() -> bpy.types.Material:
    """Plated steel: screws, hinges, brackets."""
    return plain("zinc", (0.55, 0.56, 0.57), roughness=0.38, metallic=1.0)


def glass() -> bpy.types.Material:
    return plain("glass", (1.0, 1.0, 1.0), roughness=0.03, Transmission_Weight=1.0, IOR=1.5)


def lamp(name: str, colour: tuple, strength: float) -> bpy.types.Material:
    """A small light that shows its colour: a pilot lamp, a lit screen."""
    return plain(name, colour, roughness=0.3, Emission_Color=(*colour, 1.0), Emission_Strength=strength)
