"""
What the people are made of, for Cycles: one material for each kind of surface
that surfaces.py tells apart, all drawn from the library's own texture maps
(colour, normal, specular).

The library's materials cannot be used as they are. The files name textures on
the artist's own disk, and Blender's importers read the 3ds Max materials as
metal. So every material is built here from nothing: skin that lets light in,
eyes with a wet surface, cloth that is dull and a little fuzzy, leather, the
hard plastic of a helmet.
"""

import math
from pathlib import Path

import bpy

from in_blender.people.build.surfaces import CLOTH, EYES, FACE, FOOTWEAR, HELMET, MOUTH, SKIN, Surface
from in_blender.people.nodes import Nodes

# How far red, green and blue light travels under skin, relative to each other, and the scale of it in metres.
SCATTER_RADIUS, SCATTER_SCALE = (1.0, 0.37, 0.19), 0.004
# Hair, brows and stubble are painted into the face's colour map. They are told from skin by being dark.
DARKEST_SKIN, DARKEST_HAIR = 0.34, 0.16
# The specular maps are dark all over; this much and above is the glossiest a map gets (lips, hi-vis tape).
GLOSSIEST_IN_MAPS = 0.4
HI_VIS_ORANGE_HUE = 0.032
FOLDS_TO_THE_METRE, FOLD_DEPTH = 16.0, 0.004
DIRT = (0.16, 0.14, 0.12)
# The maps are laid out at about 1.6 m of cloth to their whole width. A thread every 0.8 mm is coarse
# for cloth, but finer ones could not be told from none at all at the distances the camera keeps.
THREADS_ACROSS_THE_MAPS = 2000.0


class Recipe(Nodes):
    """One material under construction, over one set of the library's texture maps."""

    def __init__(self, name: str, maps: Path):
        """maps is the path the three files share, for example .../Textures/m107_body."""
        super().__init__(name)
        self.maps = maps
        self.colour = self.map("color", is_colour=True)
        self.gloss = self.map("specular", is_colour=False)
        # Where each point is on the body as it stands at rest (the mesh keeps that): patterns laid
        # out over it stay on the body as it bends.
        self.at_rest = self.add("ShaderNodeAttribute", attribute_name="rest_position").outputs["Vector"]
        self.set(self.surface, {"Base Color": self.colour})

    def map(self, kind: str, is_colour: bool):
        node = self.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(f"{self.maps}_{kind}.tga", check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if is_colour else "Non-Color"
        return node.outputs["Color"]

    def roughness_from_gloss(self, dullest: float, glossiest: float, uneven: float = 0.0):
        """Rough where the specular map is dark, down to `glossiest` where it is brightest,
        and a little more or less from place to place."""
        roughness = self.spread(self.gloss, 0.0, GLOSSIEST_IN_MAPS, dullest, glossiest)
        if uneven:
            roughness = self.sum(roughness, self.spread(self.noise(self.at_rest, 160.0, 4.0), 0.0, 1.0, -uneven, uneven))
        self.set(self.surface, {"Roughness": roughness})
        return roughness

    def relief(self, strength: float = 1.0):
        """The library's normal map. Its green points up, as Blender expects."""
        relief = self.add("ShaderNodeNormalMap", {"Color": self.map("normal", is_colour=False), "Strength": strength})
        self.set(self.surface, {"Normal": relief.outputs["Normal"]})
        return relief.outputs["Normal"]

    def hue_saturation_brightness(self) -> tuple:
        parts = self.add("ShaderNodeSeparateColor", {"Color": self.colour}, mode="HSV").outputs
        return parts["Red"], parts["Green"], parts["Blue"]

    def lets_light_in(self, weight) -> None:
        """Light goes a few millimetres into the surface and comes out again redder, as it does in skin."""
        self.surface.subsurface_method = "RANDOM_WALK_SKIN"
        self.set(self.surface, {"Subsurface Weight": weight, "Subsurface Radius": SCATTER_RADIUS,
                                "Subsurface Scale": SCATTER_SCALE, "IOR": 1.4})

    def folded(self, relief):
        """Soft folds a few centimetres across, on top of the creases the maps have: without
        them a sleeve is a smooth tube and a vest a flat board."""
        return self.bumps(self.noise(self.at_rest, FOLDS_TO_THE_METRE, 2.0), 1.0, FOLD_DEPTH, on_top_of=relief)

    def soiled(self, colour, amount: float):
        """The colour with dust and dirt on it in patches, `amount` of it at the most."""
        patches = self.spread(self.noise(self.at_rest, 6.0, 6.0), 0.42, 0.78, 0.0, amount)
        return self.mixed(patches, colour, DIRT)

    def woven(self, relief, strength: float) -> None:
        """Threads crossing each other, too fine to see from a metre but there from close by."""
        layout = self.add("ShaderNodeTexCoord").outputs["UV"]
        # The wave texture draws one band for every 2 pi / 20 of its vector.
        warp, weft = (self.add("ShaderNodeTexWave", {"Vector": layout, "Scale": math.pi * THREADS_ACROSS_THE_MAPS / 10.0},
                               bands_direction=direction, wave_profile="SIN").outputs["Fac"] for direction in ("X", "Y"))
        self.set(self.surface, {"Normal": self.bumps(self.times(warp, weft), strength, 0.0002, on_top_of=relief)})


def face(recipe: Recipe, wears: str) -> None:
    """Skin, with the hair, the brows and the stubble that are painted into the same map."""
    brightness = recipe.hue_saturation_brightness()[2]
    recipe.lets_light_in(recipe.spread(brightness, DARKEST_HAIR, DARKEST_SKIN, 0.0, 1.0))
    recipe.roughness_from_gloss(0.62, 0.34, uneven=0.04)
    recipe.relief()


def skin(recipe: Recipe, wears: str) -> None:
    """Hands, and arms where they are bare."""
    recipe.lets_light_in(1.0)
    recipe.roughness_from_gloss(0.62, 0.36, uneven=0.04)
    recipe.relief()


def eyes(recipe: Recipe, wears: str) -> None:
    """Eyeballs: wet, so that each lamp shows in them as a small bright point. The map's whites
    are whiter than any eye's; they are taken down a little."""
    recipe.set(recipe.surface, {"Base Color": recipe.mixed(0.22, recipe.colour, (0.0, 0.0, 0.0)), "Roughness": 0.12,
                                "IOR": 1.376, "Coat Weight": 1.0, "Coat Roughness": 0.03})


def mouth(recipe: Recipe, wears: str) -> None:
    """Teeth, gums and tongue: wet too. Little light gets into a mouth, so the map, painted dark
    as if in shadow already, is lightened."""
    lighter = recipe.add("ShaderNodeHueSaturation", {"Color": recipe.colour, "Value": 1.7}).outputs["Color"]
    recipe.set(recipe.surface, {"Base Color": lighter, "Roughness": 0.25, "Coat Weight": 0.6, "Coat Roughness": 0.08})
    recipe.relief()


def cloth(recipe: Recipe, wears: str) -> None:
    """Woven and knitted cloth: dull, with the soft light edge that its fibres give it, lying in
    soft folds and no longer clean."""
    roughness = recipe.roughness_from_gloss(0.95, 0.7, uneven=0.03)
    recipe.set(recipe.surface, {"Specular IOR Level": 0.3, "Sheen Weight": 0.35, "Sheen Roughness": 0.5})
    colour = hi_vis(recipe, roughness) if wears == "hi_vis" else recipe.colour
    recipe.set(recipe.surface, {"Base Color": recipe.soiled(colour, 0.35)})
    recipe.woven(recipe.folded(recipe.relief()), 0.5)


def hi_vis(recipe: Recipe, roughness):
    """A hi-vis vest worn over the clothes, in the same maps: its orange is made as strong as
    fluorescent cloth is, and its two reflective bands shine like the glass-bead tape they are.
    Returns the colour of the cloth with the vest in its true orange."""
    hue, saturation, brightness = recipe.hue_saturation_brightness()
    is_orange = recipe.times(recipe.spread(hue, 0.10, 0.08, 0.0, 1.0), recipe.spread(saturation, 0.45, 0.6, 0.0, 1.0))
    strong = recipe.add("ShaderNodeCombineColor", {"Red": HI_VIS_ORANGE_HUE, "Green": 1.0,
                                                   "Blue": recipe.spread(brightness, 0.0, 0.85, 0.0, 1.0)}, mode="HSV")
    is_tape = recipe.times(recipe.spread(recipe.gloss, 0.2, 0.3, 0.0, 1.0), recipe.spread(saturation, 0.35, 0.2, 0.0, 1.0))
    # The beads glint one by one: a fine sparkle in the tape's gloss.
    sparkle = recipe.spread(recipe.noise(recipe.at_rest, 2600.0, 0.0), 0.35, 0.65, 0.22, 0.5)
    recipe.set(recipe.surface, {
        "Metallic": recipe.times(is_tape, 0.6),
        "Roughness": recipe.add("ShaderNodeMix", {"Factor": is_tape, "A": roughness, "B": sparkle}).outputs["Result"],
        "Sheen Weight": recipe.spread(is_tape, 0.0, 1.0, 0.35, 0.0)})
    return recipe.mixed(is_orange, recipe.colour, strong.outputs["Color"])


def footwear(recipe: Recipe, wears: str) -> None:
    """Leather and rubber: smoother than cloth, with no fuzz."""
    recipe.roughness_from_gloss(0.75, 0.4, uneven=0.05)
    recipe.relief()


def helmet(recipe: Recipe, wears: str) -> None:
    """A hard hat: moulded plastic with a slight shine, dulled where it has been knocked about."""
    scuffed = recipe.spread(recipe.noise(recipe.at_rest, 45.0, 5.0), 0.3, 0.7, 0.28, 0.5)
    recipe.set(recipe.surface, {"Roughness": scuffed, "IOR": 1.5})
    recipe.relief(0.6)


MAKERS = {FACE: face, SKIN: skin, EYES: eyes, MOUTH: mouth, CLOTH: cloth, FOOTWEAR: footwear, HELMET: helmet}


def make(surface: Surface, textures: Path, role: str, wears: str) -> bpy.types.Material:
    recipe = Recipe(f"{role} {surface.kind}", textures / surface.maps)
    MAKERS[surface.kind](recipe, wears)
    return recipe.material
