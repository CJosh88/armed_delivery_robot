"""
What lies on a thing and can be taken from it or put on it: the packages on the
shelves and on the packing station, the keycard on the desk.

Every item that may ever lie on a thing is made with it. The state names at
most one item per cell; that one is shown and the others are hidden.
"""

import bpy

from in_blender.warehouse.things.timeline import key_shown, lying_in, set_shown


class Lying:
    def __init__(self, cell: list[int], parts: dict[str, bpy.types.Object]):
        """parts: for each item name, the part that shows it lying here."""
        self.cell, self.parts = cell, parts

    def show(self, state: dict) -> None:
        here = lying_in(state, self.cell)
        for item, part in self.parts.items():
            set_shown(part, item == here)

    def play(self, shot: dict, clock) -> None:
        """The item is there or gone from the moment of each change of the shot."""
        self.key(shot["start"], 1)
        for change in shot["changes"]:
            self.key(change, clock.frame_at(change["at"]))

    def key(self, state: dict, frame: float) -> None:
        self.show(state)
        for part in self.parts.values():
            key_shown(part, frame)
