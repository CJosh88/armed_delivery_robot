"""
Blood, for a person whose state says "bleeding": a small pool with a few drops
on the floor beside them, and blood on the body itself, a trickle down the side
of the face from under the helmet and a soaked patch on a sleeve.

The blood on the body is laid over the character's own materials as patches
that keep their place on the body as it stands at rest, so they stay on the
skin and the cloth however the person is posed. One number in each material
says whether its blood shows: 0 on someone who is not bleeding.

The blood of someone shot is another matter, and is in gunshot.py.
"""

from typing import NamedTuple

import bpy
from mathutils import Vector

from in_blender.people.around import frame_of
from in_blender.people.nodes import Nodes

ON_SKIN, IN_CLOTH, ON_FLOOR = (0.13, 0.004, 0.004), (0.13, 0.006, 0.006), (0.085, 0.004, 0.004)
# How rough blood is: a pool is wet and mirrors the lamps, what has run over skin or into cloth is drying.
WET, DRYING = 0.16, 0.5
SHOWS = "blood shows"           # the node of a material that shows its blood (1) or hides it (0)
RAGGED = 0.3                    # how far a patch's edge wanders in and out, as a share of its size
# How many times to the metre an edge wanders: finely on a body, in slow lobes where blood has run over a floor.
WANDERS_ON_BODY, WANDERS_ON_FLOOR = 55.0, 13.0

# The floor's pool: a plane this wide, lying this far above the floor so as not to share its surface.
POOL_PLANE, POOL_OVER_FLOOR = 0.7, 0.0015
POOL_RADIUS, DROPS_WITHIN = 0.09, 0.28
# Where the pool is, in the person's own frame: under the head of someone lying, else beside the knees.
POOL_BY_POSE, POOL_USUALLY = {"slumped": (0.20, -0.74)}, (0.34, 0.40)


class Patch(NamedTuple):
    surface: str        # the kind of surface it is on, the last word of the material's name
    middle: tuple       # where it is on the body as it stands at rest, metres in the character's frame
    radii: tuple        # how far it reaches from there ahead, sideways and up
    colour: tuple


# A cut on the left brow under the helmet's rim, the trickle from it past the eye and down the
# cheek, and the right forearm's sleeve, which has been held over the head.
PATCHES = {"victim": [Patch("face", (0.095, 0.052, 1.722), (0.05, 0.017, 0.012), ON_SKIN),
                      Patch("face", (0.095, 0.056, 1.655), (0.05, 0.012, 0.075), ON_SKIN),
                      Patch("cloth", (0.03, -0.50, 1.14), (0.07, 0.07, 0.07), IN_CLOTH)]}


class Over(Nodes):
    """A material that is there already, to lay something over what it has."""

    def __init__(self, material: bpy.types.Material):
        self.material = material
        self.nodes, self.links = material.node_tree.nodes, material.node_tree.links
        self.surface = self.nodes["Principled BSDF"]

    def now(self, name: str):
        """What feeds an input of the surface now."""
        return self.surface.inputs[name].links[0].from_socket


class Blood:
    def __init__(self, scene: bpy.types.Scene):
        self.scene = scene
        self.pools = {}         # role -> the pool on the floor by that person, made when first needed

    def show(self, role: str, body: bpy.types.Object, person: dict | None) -> None:
        """The blood of one person as their state has it: there, or not."""
        bleeding = bool(person and person.get("bleeding"))
        self.show_on_body(role, body, bleeding)
        if bleeding or role in self.pools:
            self.show_on_floor(role, person, bleeding)

    def show_on_body(self, role: str, body: bpy.types.Object, bleeding: bool) -> None:
        for slot in body.material_slots:
            patches = patches_on(role, slot.material)
            if patches and bleeding and SHOWS not in slot.material.node_tree.nodes:
                lay_over(slot.material, patches)
            if SHOWS in slot.material.node_tree.nodes:
                slot.material.node_tree.nodes[SHOWS].outputs[0].default_value = 1.0 if bleeding else 0.0

    def show_on_floor(self, role: str, person: dict | None, bleeding: bool) -> None:
        if role not in self.pools:
            self.pools[role] = pool(self.scene, role)
        self.pools[role].hide_render = not bleeding
        if bleeding:
            beside = POOL_BY_POSE.get(person["pose"], POOL_USUALLY)
            place = frame_of(person["position"], person["yaw_degrees"]) @ Vector((*beside, POOL_OVER_FLOOR))
            self.pools[role].location = place


def patches_on(role: str, material: bpy.types.Material) -> list[Patch]:
    """The patches of blood that someone of this role has on this material of their body."""
    return [patch for patch in PATCHES.get(role, []) if material.name.endswith(patch.surface)]


def lay_over(material: bpy.types.Material, patches: list[Patch]) -> None:
    """Gives a material its blood: the colour and the dull shine of it inside the patches."""
    over = Over(material)
    at_rest = over.add("ShaderNodeAttribute", attribute_name="rest_position").outputs["Vector"]
    shows = over.add("ShaderNodeValue")
    shows.name = SHOWS
    covered = over.times(most(over, [blot(over, at_rest, patch) for patch in patches]), shows.outputs[0])
    rough = over.add("ShaderNodeMix", {"Factor": covered, "A": over.now("Roughness"), "B": DRYING}).outputs["Result"]
    over.set(over.surface, {"Base Color": over.mixed(covered, over.now("Base Color"), patches[0].colour), "Roughness": rough})


def blot(over: Nodes, place, patch: Patch):
    """1 inside a patch and 0 outside it, with a ragged edge."""
    scale = tuple(1.0 / radius for radius in patch.radii)
    middle = tuple(-middle / radius for middle, radius in zip(patch.middle, patch.radii))
    in_patch = over.add("ShaderNodeMapping", {"Vector": place, "Scale": scale, "Location": middle}).outputs["Vector"]
    return ragged_disc(over, in_patch, place, 1.0, WANDERS_ON_BODY)


def ragged_disc(over: Nodes, from_middle, place, radius: float, wanders: float):
    """1 within radius of the middle and 0 beyond it, the edge wandering in and out so many times to the metre."""
    distance = over.add("ShaderNodeVectorMath", {0: from_middle}, operation="LENGTH").outputs["Value"]
    wandering = over.spread(over.noise(place, wanders, 3.0), 0.25, 0.75, -RAGGED * radius, RAGGED * radius)
    return over.spread(over.sum(distance, wandering), radius, 0.8 * radius, 0.0, 1.0)


def most(over: Nodes, values: list):
    highest = values[0]
    for value in values[1:]:
        highest = over.add("ShaderNodeMath", {0: highest, 1: value}, operation="MAXIMUM").outputs["Value"]
    return highest


def pool(scene: bpy.types.Scene, role: str) -> bpy.types.Object:
    """A level square just above the floor that shows nothing but a pool of blood in its middle and drops around it."""
    half = POOL_PLANE / 2
    mesh = bpy.data.meshes.new(f"{role} blood")
    mesh.from_pydata([(-half, -half, 0.0), (half, -half, 0.0), (half, half, 0.0), (-half, half, 0.0)], [], [(0, 1, 2, 3)])
    mesh.materials.append(bpy.data.materials.get(POOL_MATERIAL) or pool_material())
    thing = bpy.data.objects.new(f"{role} blood", mesh)
    scene.collection.objects.link(thing)
    return thing


POOL_MATERIAL = "blood on floor"


def pool_material() -> bpy.types.Material:
    nodes = Nodes(POOL_MATERIAL)
    place = nodes.add("ShaderNodeTexCoord").outputs["Object"]
    puddle = ragged_disc(nodes, place, place, POOL_RADIUS, WANDERS_ON_FLOOR)
    distance = nodes.add("ShaderNodeVectorMath", {0: place}, operation="LENGTH").outputs["Value"]
    drops = nodes.times(nodes.spread(nodes.noise(place, 34.0, 2.0), 0.68, 0.72, 0.0, 1.0),
                        nodes.spread(distance, DROPS_WITHIN, POOL_RADIUS, 0.0, 1.0))
    nodes.set(nodes.surface, {"Base Color": (*ON_FLOOR, 1.0), "Roughness": WET, "Alpha": most(nodes, [puddle, drops])})
    return nodes.material
