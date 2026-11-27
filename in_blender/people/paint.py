"""
Paint that someone is covered in from head to foot: the protester of the
protest scenario, who is green all over.

It is laid over the character's own materials as blood is (blood.py), fixed to
the body as it stands at rest: skin, hair and clothes alike, the eyes and the
inside of the mouth left as they are. It does not cover quite everything.
Blotches of skin and cloth show through, so that it reads as paint on a person
and not as a green one.
"""

import bpy

from in_blender.people.blood import Over
from in_blender.people.blood_stain import between

PAINTED = ("face", "skin", "cloth", "footwear")     # how the names of the materials end that take paint
MARK = "paint covers"           # the node of a material that has its paint
BLOTCHES = 7.0                  # how many times to the metre the cover breaks up
BARE_BELOW, EDGE = 0.36, 0.05   # of the blotches' pattern: what is left bare, and how soft the edge of the paint is
STREAKS = 40.0                  # how many times to the metre the paint is thicker and thinner
THIN_IS_DARKER = 0.55           # how much of its colour the paint keeps where it lies thin
WET = 0.33                      # how rough paint is that has not quite dried


def cover(body: bpy.types.Object, colour: tuple) -> None:
    """Paints the body all over with that colour (linear red, green and blue). Once is enough."""
    for slot in body.material_slots:
        material = slot.material
        if material.name.endswith(PAINTED) and MARK not in material.node_tree.nodes:
            lay_over(material, colour)


def lay_over(material: bpy.types.Material, colour: tuple) -> None:
    over = Over(material)
    at_rest = over.add("ShaderNodeAttribute", attribute_name="rest_position").outputs["Vector"]
    covered_by = over.add("ShaderNodeMapRange", {"Value": over.noise(at_rest, BLOTCHES, 4.0), "From Min": BARE_BELOW,
                                                 "From Max": BARE_BELOW + EDGE, "To Min": 0.0, "To Max": 1.0}, clamp=True)
    covered_by.name = MARK
    covered = covered_by.outputs["Result"]
    thin = over.spread(over.noise(at_rest, STREAKS, 3.0, stretch=(1.0, 1.0, 0.3)), 0.35, 0.7, 0.0, 1.0)
    paint = over.mixed(thin, colour, tuple(THIN_IS_DARKER * part for part in colour))
    changed = {"Base Color": over.mixed(covered, over.now("Base Color"), paint),
               "Roughness": between(over, covered, feeding(over, "Roughness"), WET)}
    # Paint lets no light into the skin under it and lays the fuzz of cloth flat.
    for name in ("Subsurface Weight", "Sheen Weight"):
        changed[name] = between(over, covered, feeding(over, name), 0.0)
    over.set(over.surface, changed)


def feeding(over: Over, name: str):
    """What an input of the surface has now: the socket that feeds it, or its fixed value."""
    socket = over.surface.inputs[name]
    return socket.links[0].from_socket if socket.is_linked else socket.default_value
