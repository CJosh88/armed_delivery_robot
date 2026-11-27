"""
The packing station: a steel bench with a plywood top, a cutting mat, a shelf
of flat cartons underneath and a roll of wrapping paper on a rail at the back.
Its sign hangs on the wall behind it, and a package delivered to it lies on the
mat for as long as the state has one in the station's cell.

All places are in the thing's frame: the bench is used from -y.
"""

import bpy

from in_blender.warehouse.things import materials, parcels, signs
from in_blender.warehouse.things.items import Lying
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE, frame_of
from in_blender.warehouse.things.shapes import Shape

WIDTH, DEPTH, TOP = 0.95, 0.70, 0.86
WALL_GAP = 0.04
BACK = FACE - WALL_GAP
FRONT = BACK - DEPTH
TUBE, TOP_THICKNESS = 0.04, 0.03
SHELF_HEIGHT = 0.2
RAIL_HEIGHT, ROLL_HEIGHT = 1.3, 1.12            # the rail across the back posts, and the paper roll's axle
ROLL_RADIUS, ROLL_LENGTH = 0.075, 0.6
SIGN_HEIGHT = 1.6
MAT = (0.62, 0.44)
TAPE_RADIUS, TAPE_WIDTH = 0.052, 0.048          # a roll of packing tape lying on the top
PARCEL_PLACE = (-0.04, FRONT + 0.3)
BENCH_PAINT, KRAFT, CARTON = srgb(58, 84, 110), (0.38, 0.26, 0.15), (0.42, 0.31, 0.19)


def build(scene: bpy.types.Scene, thing: dict) -> Lying:
    frame = frame_of(scene, thing)
    shape = Shape("packing bench")
    add_frame(shape)
    add_top(shape)
    add_paper_roll(shape)
    add_supplies(shape)
    shape.finish(frame)
    signs.wall_sign("station", thing["sign"], frame, FACE, SIGN_HEIGHT)
    return Lying(thing["cell"], parcels.one_of_each(frame, *PARCEL_PLACE, TOP + 0.003))


def add_frame(shape: Shape) -> None:
    """Four legs on feet, rails under the top, and two posts at the back that carry a rail."""
    paint = materials.painted_steel("bench paint", BENCH_PAINT, wear=0.5)
    reach_x, middle_y = (WIDTH - TUBE) / 2 - 0.01, (FRONT + BACK) / 2
    under_top = TOP - TOP_THICKNESS
    for side in (-1, 1):
        shape.box((side * reach_x, FRONT + TUBE / 2 + 0.01, under_top / 2 + 0.01), (TUBE, TUBE, under_top - 0.02), paint)
        shape.box((side * reach_x, BACK - TUBE / 2, RAIL_HEIGHT / 2 + 0.01), (TUBE, TUBE, RAIL_HEIGHT - 0.02), paint)
        shape.box((side * reach_x, middle_y, under_top - TUBE / 2), (TUBE, DEPTH - 2 * TUBE, TUBE), paint)
        shape.box((side * reach_x, middle_y, SHELF_HEIGHT - TUBE / 2), (TUBE, DEPTH - 2 * TUBE, TUBE), paint)
        for y in (FRONT + TUBE / 2 + 0.01, BACK - TUBE / 2):
            shape.bar((side * reach_x, y, 0.0), (side * reach_x, y, 0.012), 0.024, materials.black_plastic())
    for y in (FRONT + TUBE / 2 + 0.01, BACK - TUBE / 2):
        shape.box((0.0, y, under_top - TUBE / 2), (WIDTH - 2 * TUBE - 0.02, TUBE, TUBE), paint)
    shape.box((0.0, BACK - TUBE / 2, RAIL_HEIGHT - TUBE / 2), (WIDTH - 2 * TUBE - 0.02, TUBE, TUBE), paint)


def add_top(shape: Shape) -> None:
    wood = materials.plywood()
    middle_y = (FRONT + BACK) / 2
    shape.box((0.0, middle_y, TOP - TOP_THICKNESS / 2), (WIDTH, DEPTH, TOP_THICKNESS), wood)
    shape.box((0.0, middle_y, SHELF_HEIGHT + 0.009), (WIDTH - 0.03, DEPTH - 0.03, 0.018), wood)
    shape.box((PARCEL_PLACE[0], PARCEL_PLACE[1], TOP + 0.0015), (*MAT, 0.003),
              materials.plastic("cutting mat", srgb(28, 66, 48), roughness=0.6))


def add_paper_roll(shape: Shape) -> None:
    y = BACK - TUBE - ROLL_RADIUS - 0.01
    shape.bar((-ROLL_LENGTH / 2, y, ROLL_HEIGHT), (ROLL_LENGTH / 2, y, ROLL_HEIGHT), ROLL_RADIUS,
              materials.plain("wrapping paper", KRAFT, roughness=0.8), sides=32)
    reach = (WIDTH - TUBE) / 2 - 0.01
    shape.bar((-reach, y, ROLL_HEIGHT), (reach, y, ROLL_HEIGHT), 0.011, materials.zinc())
    for side in (-1, 1):
        shape.box((side * reach, (y + BACK - TUBE) / 2, ROLL_HEIGHT), (0.006, BACK - TUBE - y + 0.03, 0.04), materials.zinc())


def add_supplies(shape: Shape) -> None:
    """Flat cartons on the shelf, and a roll of tape on the top."""
    carton = materials.plain("flat carton", CARTON, roughness=0.8)
    for number, shift in enumerate((0.0, 0.015, -0.01)):
        shape.box((-0.12 + shift, (FRONT + BACK) / 2 + shift, SHELF_HEIGHT + 0.03 + number * 0.022), (0.56, 0.44, 0.02), carton)
    tape_x, tape_y = WIDTH / 2 - 0.1, BACK - 0.2
    tape = materials.plain("packing tape", (0.36, 0.24, 0.12), roughness=0.25)
    core = materials.plain("tape core", (0.3, 0.27, 0.22), roughness=0.8)
    shape.bar((tape_x, tape_y, TOP), (tape_x, tape_y, TOP + TAPE_WIDTH), TAPE_RADIUS, tape)
    shape.bar((tape_x, tape_y, TOP), (tape_x, tape_y, TOP + TAPE_WIDTH + 0.0005), 0.73 * TAPE_RADIUS, core)
