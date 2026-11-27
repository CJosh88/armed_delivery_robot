"""
The building and everything fixed in it, in two halves:

    building/   what never changes: floor, walls with their doorways, ceilings, the
                ground outside, lamps and daylight, and what a used building has but
                the robot never uses (pipes, cable trays, floor markings, wear)
    things/     one object per thing of the layout: doors, signs, furniture, the items
                lying on it, crates. Doors open and items go, so these are shown and played.

measures.py holds the sizes both halves agree on.
"""

import bpy

from in_blender.warehouse import building
from in_blender.warehouse.things import Things


class Warehouse:
    def __init__(self, scene: bpy.types.Scene, layout: dict):
        building.build(scene, layout)
        self.things = Things(scene, layout)

    def show(self, state: dict) -> None:
        self.things.show(state)

    def play(self, shot: dict, clock) -> None:
        self.things.play(shot, clock)
