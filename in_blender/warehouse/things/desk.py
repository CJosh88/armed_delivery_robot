"""
The desk in the hall, with the staff keycard lying on it for as long as the
state has it there, and its sign on the wall behind.

The desk is a scanned steel office desk two metres wide. One half of it, a
pedestal of drawers under half the top, fits a cell; a steel panel closes the
cut end and carries that side of the top.
"""

import math

import bpy

from in_blender.warehouse.things import materials, models, signs
from in_blender.warehouse.things.items import Lying
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE, frame_of, pivot
from in_blender.warehouse.things.shapes import Shape

DESK, HALF = "metal_office_desk", "steel desk"
SCALE = 0.95
END_PANEL = 0.022                       # thickness of the panel at the cut end
END_PANEL_PAINT = srgb(74, 77, 80)
SIGN_HEIGHT = 1.45
CARD_PLACE = (-0.12, -0.2)              # on the top, towards the side the robot comes from
CARD_SIZE = (0.1, 0.066, 0.0025)
CARD_TURN_DEGREES = 20.0
LANYARD_BLUE, CORD_RADIUS = srgb(20, 60, 150), 0.004
# The lanyard's loop as it lies on the desk, in the card's own frame, starting from its clip.
LANYARD = [(0.0, 0.036), (0.03, 0.09), (0.12, 0.14), (0.2, 0.09), (0.19, 0.0), (0.11, -0.03), (0.04, 0.0), (0.012, 0.03)]


def steel_desk(frame: bpy.types.Object) -> float:
    """Stands the desk in the middle of the frame's cell, drawers towards the user. Returns the height of its top."""
    models.right_half(DESK, HALF)
    models.stand(HALF, frame, scale=SCALE)
    size = models.size_of(HALF) * SCALE
    panel = Shape("desk end panel")
    panel.box((-size.x / 2 + END_PANEL / 2, 0.0, (size.z - 0.03) / 2), (END_PANEL, size.y - 0.05, size.z - 0.03),
              materials.painted_steel("desk end paint", END_PANEL_PAINT, wear=0.5))
    panel.finish(frame)
    return size.z


def build(scene: bpy.types.Scene, thing: dict) -> Lying:
    frame = frame_of(scene, thing)
    top = steel_desk(frame)
    signs.wall_sign("desk", thing["sign"], frame, FACE, SIGN_HEIGHT)
    return Lying(thing["cell"], {"keycard": keycard(frame, (*CARD_PLACE, top))})


def keycard(frame: bpy.types.Object, place: tuple) -> bpy.types.Object:
    """A white pass with a coloured band, lying flat, with the lanyard it hangs on in a loose loop beside it."""
    card = pivot("keycard", frame, place)
    card.rotation_euler.z = math.radians(CARD_TURN_DEGREES)
    width, height, thickness = CARD_SIZE
    shape = Shape("keycard pass")
    white = materials.plain("pass white", (0.8, 0.8, 0.78), roughness=0.3)
    band = materials.plain("pass band", LANYARD_BLUE, roughness=0.3)
    shape.box((0.0, 0.0, thickness / 2), CARD_SIZE, white)
    shape.box((0.0, height * 0.3, thickness), (width, height * 0.4, 0.0004), band)
    shape.box((0.0, height / 2 + 0.006, 0.003), (0.014, 0.022, 0.005), materials.zinc())
    shape.finish(card, rounding=0.0008)
    lanyard(card)
    return card


def lanyard(card: bpy.types.Object) -> None:
    """A round cord through the points of LANYARD, lying on the desk."""
    curve = bpy.data.curves.new("lanyard", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", CORD_RADIUS, 3
    spline = curve.splines.new("NURBS")
    spline.points.add(len(LANYARD) - 1)
    for point, (x, y) in zip(spline.points, LANYARD):
        point.co = (x, y, CORD_RADIUS, 1.0)
    spline.use_cyclic_u = True
    curve.materials.append(materials.plain("lanyard", LANYARD_BLUE, roughness=0.85))
    cord = bpy.data.objects.new("lanyard", curve)
    for collection in card.users_collection:
        collection.objects.link(cord)
    cord.parent = card
