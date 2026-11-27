"""
Where a thing of the layout stands. Every thing is built in a frame of its own:
the origin on the floor at the centre of its cell, x to the right and z up for
whoever stands in front of it, y away from them. So the side a thing is used
from looks along -y, the face of its cell on that side is at y = -FACE, and the
wall behind a free-standing thing begins at y = +FACE.
"""

import math

import bpy

from in_blender.warehouse.measures import CELL, centre_of

FACE = CELL / 2                 # from the centre of a cell to each of its faces
TURN_DEGREES = {"south": 0.0, "east": 90.0, "north": 180.0, "west": -90.0}


def frame_of(scene: bpy.types.Scene, thing: dict) -> bpy.types.Object:
    """An empty carrying the thing's own frame. What is hung on it stands in the thing's cell, turned as the thing faces."""
    column, row = thing["cell"]
    frame = bpy.data.objects.new(f"{thing['kind']}_{column}_{row}", None)
    frame.location = (*centre_of(thing["cell"]), 0.0)
    frame.rotation_euler = (0.0, 0.0, math.radians(TURN_DEGREES[thing["facing"]]))
    scene.collection.objects.link(frame)
    return frame


def hang(part: bpy.types.Object, parent: bpy.types.Object, location: tuple = (0.0, 0.0, 0.0),
         turn_degrees: float = 0.0) -> bpy.types.Object:
    """Fixes a part to its parent at a place in the parent's frame, turned about the vertical."""
    part.parent = parent
    part.location = location
    part.rotation_euler = (0.0, 0.0, math.radians(turn_degrees))
    return part


def pivot(name: str, parent: bpy.types.Object, location: tuple) -> bpy.types.Object:
    """An empty on the parent for parts that move together: a door leaf on its hinges, an item that can be taken."""
    empty = bpy.data.objects.new(name, None)
    for collection in parent.users_collection:
        collection.objects.link(empty)
    return hang(empty, parent, location)
