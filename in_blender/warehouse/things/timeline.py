"""
Showing and hiding parts, at once or at a frame of a shot.

A part is an object with whatever hangs on it. Hiding the object alone would
leave its children in the picture, so each switch goes through all of them.
"""

import bpy


def family(part: bpy.types.Object) -> list[bpy.types.Object]:
    return [part, *part.children_recursive]


def set_shown(part: bpy.types.Object, shown: bool) -> None:
    for member in family(part):
        member.hide_render = not shown


def key_shown(part: bpy.types.Object, frame: float) -> None:
    """Fixes whether the part is shown from this frame on, until its next such key."""
    for member in family(part):
        member.keyframe_insert("hide_render", frame=round(frame))


def lying_in(state: dict, cell: list[int]) -> str | None:
    """The name of the item that the state has lying in a cell, if any."""
    return next((entry["item"] for entry in state["items"] if entry["cell"] == cell), None)
