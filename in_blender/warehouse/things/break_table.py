"""
The table in the break room, with a mug on it. The scanned table is brought
down to the size of its cell.
"""

import bpy

from in_blender.warehouse.things import materials, models
from in_blender.warehouse.things.placing import frame_of

TABLE, MUG = "wooden_table_02", "mug"
TABLE_SCALE = (0.84, 0.84, 0.93)        # of a table 1.13 m long, 0.71 m deep and 0.80 m high
MUG_PLACE, MUG_TURN_DEGREES = (0.2, -0.08), 35.0


def build(scene: bpy.types.Scene, thing: dict) -> None:
    frame = frame_of(scene, thing)
    models.stand(TABLE, frame, scale=TABLE_SCALE)
    top = models.size_of(TABLE).z * TABLE_SCALE[2]
    models.bare(MUG, materials.plain("mug glaze", (0.72, 0.7, 0.66), roughness=0.12))
    models.stand(MUG, frame, *MUG_PLACE, top, MUG_TURN_DEGREES)
