"""
What the robot is made of. Every material is worked out by the renderer from
noise, so nothing is downloaded: paint that has faded in patches, been
scratched and has chipped along its edges, dark anodised aluminium rubbed
bright where it is handled, rubber with dust in it.

A part's faces name their material by one of the numbers below; `palette` gives
the materials in that order, and shapes.finish puts them on every part.
"""

import bpy

PAINT, ANODISED, RUBBER, PADS, STEEL, PLASTIC, ALUMINIUM, GLASS, RED, YELLOW, LAMP, HOSE, WARNING = range(13)

MACHINE_GREEN = (0.115, 0.2, 0.125)
BARE_METAL = (0.56, 0.56, 0.57)
BLACK_ANODISED = (0.028, 0.029, 0.033)
DUST = (0.2, 0.18, 0.15)
WORN = "worn"                   # the name under which a mesh says where its edges are (shapes.round_hard_edges)


class Recipe:
    """One material under construction: a surface shader and the nodes that feed it."""

    def __init__(self, name: str, colour: tuple, roughness: float, metallic: float = 0.0):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.nodes, self.links = self.material.node_tree.nodes, self.material.node_tree.links
        self.surface = self.nodes["Principled BSDF"]
        self.set(self.surface, {"Base Color": (*colour, 1.0), "Roughness": roughness, "Metallic": metallic})
        self.place = self.add("ShaderNodeTexCoord").outputs["Object"]

    def add(self, kind: str, inputs: dict | None = None, **settings):
        node = self.nodes.new(kind)
        for name, value in settings.items():
            setattr(node, name, value)
        self.set(node, inputs or {})
        return node

    def set(self, node, inputs: dict) -> None:
        """Gives each named input a fixed value, or joins it to another node's output."""
        for name, value in inputs.items():
            if isinstance(value, bpy.types.NodeSocket):
                self.links.new(value, node.inputs[name])
            else:
                node.inputs[name].default_value = value

    def noise(self, scale: float, detail: float = 3.0, stretch: tuple = (1.0, 1.0, 1.0)):
        """A cloudy pattern between 0 and 1 fixed to the part, so that it moves with it. A stretch
        below 1 along an axis draws the clouds out along that axis."""
        stretched = self.add("ShaderNodeMapping", {"Vector": self.place, "Scale": stretch})
        return self.add("ShaderNodeTexNoise", {"Vector": stretched.outputs["Vector"], "Scale": scale,
                                               "Detail": detail}).outputs["Fac"]

    def between(self, value, low: float, high: float, of: tuple = (0.0, 1.0)):
        """Spreads the stretch `of` a pattern over the range low to high, and no further."""
        return self.add("ShaderNodeMapRange", {"Value": value, "From Min": of[0], "From Max": of[1],
                                               "To Min": low, "To Max": high}).outputs["Result"]

    def mixed(self, share, first, second):
        """A colour between two colours; each is fixed, or comes from another node."""
        first, second = (colour if isinstance(colour, bpy.types.NodeSocket) else (*colour, 1.0) for colour in (first, second))
        return self.add("ShaderNodeMix", {"Factor": share, "A": first, "B": second}, data_type="RGBA").outputs["Result"]

    def combined(self, operation: str, first, second):
        """Two patterns or numbers put together by ADD, SUBTRACT or MULTIPLY."""
        return self.add("ShaderNodeMath", {0: first, 1: second}, operation=operation).outputs["Value"]

    def scratches(self, scale: float, along: tuple):
        """1 on thin straight strokes along one axis of the part, 0 elsewhere: the crests of a
        cloudy pattern drawn out very far along that axis. They come only here and there."""
        strokes = self.between(self.noise(scale, 1.0, along), 0.0, 1.0, of=(0.7, 0.74))
        here_and_there = self.between(self.noise(9.0), 0.0, 1.0, of=(0.4, 0.6))
        return self.combined("MULTIPLY", strokes, here_and_there)

    def worn_edges(self):
        """1 where the coating has worn through, 0 where it is whole: in broken stretches along
        the part's rounded edges, which shapes.round_hard_edges has marked on the mesh."""
        edge = self.add("ShaderNodeAttribute", attribute_name=WORN).outputs["Fac"]
        patchy = self.combined("MULTIPLY", edge, self.between(self.noise(150.0, 4.0), 0.0, 2.4))
        return self.between(patchy, 0.0, 1.0, of=(0.45, 0.7))

    def grainy(self, scale: float, strength: float, cut_in=None) -> None:
        """A fine unevenness of the surface itself, and with it any pattern of marks cut into it."""
        height = self.noise(scale, 2.0)
        if cut_in is not None:
            height = self.combined("SUBTRACT", height, cut_in)
        bump = self.add("ShaderNodeBump", {"Height": height, "Strength": strength, "Distance": 0.001})
        self.set(self.surface, {"Normal": bump.outputs["Normal"]})


def paint(name: str) -> bpy.types.Material:
    """Machine paint: faded and grubby in large patches, scratched pale, chipped to the metal along edges."""
    recipe = Recipe(name, MACHINE_GREEN, 0.45)
    faded = recipe.mixed(recipe.noise(6.0, 4.0), [0.72 * part for part in MACHINE_GREEN], [1.15 * part for part in MACHINE_GREEN])
    grubby = recipe.mixed(recipe.between(recipe.noise(2.5, 5.0), 0.0, 0.3, of=(0.5, 0.8)), faded, DUST)
    scratched = recipe.scratches(260.0, along=(0.012, 1.0, 1.0))
    marked = recipe.mixed(scratched, grubby, [2.3 * part for part in MACHINE_GREEN])
    worn = recipe.worn_edges()
    smudged = recipe.between(recipe.noise(45.0, 5.0), 0.3, 0.58)
    recipe.set(recipe.surface, {"Base Color": recipe.mixed(worn, marked, BARE_METAL), "Metallic": worn,
                                "Roughness": recipe.combined("ADD", smudged, recipe.combined("MULTIPLY", scratched, 0.25))})
    recipe.grainy(1500.0, 0.06, cut_in=scratched)
    return recipe.material


def anodised(name: str) -> bpy.types.Material:
    """Black anodised aluminium, bright where the black has been rubbed off its edges."""
    recipe = Recipe(name, BLACK_ANODISED, 0.35, metallic=1.0)
    rubbed = recipe.mixed(recipe.worn_edges(), BLACK_ANODISED, BARE_METAL)
    scratched = recipe.combined("MULTIPLY", recipe.scratches(300.0, along=(0.015, 1.0, 1.0)), 0.6)
    recipe.set(recipe.surface, {"Base Color": recipe.mixed(scratched, rubbed, BARE_METAL),
                                "Roughness": recipe.between(recipe.noise(70.0, 5.0), 0.24, 0.46)})
    return recipe.material


def rubber(name: str) -> bpy.types.Material:
    recipe = Recipe(name, (0.014, 0.014, 0.014), 0.8)
    dusty = recipe.between(recipe.noise(30.0, 4.0), 0.0, 0.35, of=(0.4, 0.8))
    recipe.set(recipe.surface, {"Base Color": recipe.mixed(dusty, (0.014, 0.014, 0.014), DUST),
                                "Roughness": recipe.between(recipe.noise(60.0, 5.0), 0.68, 0.92)})
    recipe.grainy(500.0, 0.25)
    return recipe.material


def pads(name: str) -> bpy.types.Material:
    """The gripper's pads: rubber moulded with ribs across the jaw, grey with dust between them."""
    recipe = Recipe(name, (0.018, 0.018, 0.018), 0.82)
    ribs = recipe.add("ShaderNodeTexWave", {"Vector": recipe.place, "Scale": 75.0}, bands_direction="X").outputs["Fac"]
    recipe.set(recipe.surface, {"Base Color": recipe.mixed(recipe.between(ribs, 0.3, 0.0), (0.018, 0.018, 0.018), DUST)})
    bump = recipe.add("ShaderNodeBump", {"Height": ribs, "Strength": 0.9, "Distance": 0.001})
    recipe.set(recipe.surface, {"Normal": bump.outputs["Normal"]})
    return recipe.material


def steel(name: str) -> bpy.types.Material:
    recipe = Recipe(name, (0.6, 0.6, 0.62), 0.3, metallic=1.0)
    recipe.set(recipe.surface, {"Roughness": recipe.between(recipe.noise(90.0, 5.0), 0.18, 0.42)})
    return recipe.material


def plastic(name: str) -> bpy.types.Material:
    recipe = Recipe(name, (0.02, 0.02, 0.022), 0.5)
    recipe.set(recipe.surface, {"Roughness": recipe.between(recipe.noise(40.0, 5.0), 0.4, 0.62)})
    recipe.grainy(900.0, 0.12)
    return recipe.material


def aluminium(name: str) -> bpy.types.Material:
    """Bare extruded aluminium, with the fine lines of the die running up the mast."""
    recipe = Recipe(name, (0.72, 0.72, 0.74), 0.4, metallic=1.0)
    recipe.set(recipe.surface, {"Roughness": recipe.between(recipe.noise(300.0, 5.0, stretch=(1.0, 1.0, 0.01)), 0.28, 0.55)})
    return recipe.material


def glass(name: str) -> bpy.types.Material:
    recipe = Recipe(name, (0.004, 0.004, 0.008), 0.04)
    recipe.set(recipe.surface, {"Coat Weight": 1.0, "Coat Tint": (0.55, 0.45, 1.0, 1.0)})
    return recipe.material


def red(name: str) -> bpy.types.Material:
    return Recipe(name, (0.5, 0.012, 0.01), 0.35).material


def yellow(name: str) -> bpy.types.Material:
    return Recipe(name, (0.7, 0.45, 0.02), 0.5).material


def lamp(name: str) -> bpy.types.Material:
    recipe = Recipe(name, (0.02, 0.05, 0.04), 0.3)
    recipe.set(recipe.surface, {"Emission Color": (0.15, 1.0, 0.55, 1.0), "Emission Strength": 3.0})
    return recipe.material


def hose(name: str) -> bpy.types.Material:
    """Blue air hose, a little see-through as the plastic is."""
    recipe = Recipe(name, (0.015, 0.09, 0.42), 0.22)
    recipe.set(recipe.surface, {"Transmission Weight": 0.25})
    return recipe.material


def warning(name: str) -> bpy.types.Material:
    """Yellow and black stripes, as on anything that can pinch a hand; scuffed like the paint."""
    recipe = Recipe(name, (0.7, 0.45, 0.02), 0.5)
    stripes = recipe.add("ShaderNodeTexWave", {"Vector": recipe.place, "Scale": 37.0}, bands_direction="DIAGONAL").outputs["Fac"]
    striped = recipe.mixed(recipe.between(stripes, 0.0, 1.0, of=(0.48, 0.52)), (0.62, 0.38, 0.015), (0.02, 0.02, 0.02))
    scuffed = recipe.between(recipe.noise(55.0, 4.0), 0.0, 0.6, of=(0.55, 0.75))
    recipe.set(recipe.surface, {"Base Color": recipe.mixed(scuffed, striped, DUST),
                                "Roughness": recipe.between(recipe.noise(45.0, 5.0), 0.35, 0.65)})
    return recipe.material


# In the order of the numbers at the top.
RECIPES = {"robot paint": paint, "robot anodised": anodised, "robot rubber": rubber, "robot pads": pads,
           "robot steel": steel, "robot plastic": plastic, "robot aluminium": aluminium, "robot lens": glass,
           "robot red": red, "robot yellow": yellow, "robot lamp": lamp, "robot hose": hose, "robot warning": warning}


def palette() -> list[bpy.types.Material]:
    """The robot's materials in the order of the numbers at the top, each made the first time it is asked for."""
    return [bpy.data.materials.get(name) or make(name) for name, make in RECIPES.items()]
