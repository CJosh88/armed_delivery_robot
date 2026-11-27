"""
One object per thing of the layout, each in its cell and turned as its "facing"
says: doors, shelving, furniture, wall devices, crates, and the signs the robot
reads them by. Doors open and items are taken or delivered, so those things are
shown state by state and played over a shot; the rest is built once and stays.

    placing.py              a thing's own frame: its cell, and which way it faces
    shapes.py, materials.py what the built things are made from
    models.py, scrubbing.py the scanned models, and the writing taken off them
    lettering.py, signs.py  sign text as geometry, and the plates that carry it
    doors.py                frame and leaf (door_hardware.py, door_closer.py, card_reader.py)
    shelving.py, parcels.py the storage racks and the three coloured packages
    desk.py, computer.py    the steel desk with the keycard; the same desk with the password note
    office_desk.py          the same desk in the office of the protest scenario, where the package is put
    entrance_sign.py        the sign beside the street door where that scenario is set outside
    packing_station.py, vending_machine.py, break_table.py, notice_board.py, crates.py
    wall_devices.py         control terminal, network port, emergency call button
    television.py           the TV and its static
    fallen_shelf.py         the shelf on the trapped person of the scream scenario
    graffiti.py, sprayed.py the piece being sprayed on the wall in the graffiti scenario
    items.py, timeline.py   showing what lies where, at once or at a frame of a shot
"""

import bpy

from in_blender.warehouse.things import (break_table, computer, crates, desk, entrance_sign, notice_board, office_desk,
                                         packing_station, shelving, vending_machine, wall_devices)
from in_blender.warehouse.things.doors import Door
from in_blender.warehouse.things.fallen_shelf import FallenShelf
from in_blender.warehouse.things.graffiti import Graffiti
from in_blender.warehouse.things.television import Television

# What builds each kind of thing, given the scene and the thing's entry in the layout. A builder
# returns nothing for a thing that never changes, or an object with show(state) and play(shot, clock).
BUILDERS = {
    "door": Door, "shelf": shelving.build, "desk": desk.build, "station": packing_station.build,
    "vending": vending_machine.build, "table": break_table.build, "board": notice_board.build,
    "terminal": wall_devices.terminal, "port": wall_devices.port, "alarm": wall_devices.alarm,
    "computer": computer.build, "tv": Television, "crates": crates.build, "office_desk": office_desk.build,
}
SCENARIO_WITH_FALLEN_SHELF = "scream"


class Things:
    def __init__(self, scene: bpy.types.Scene, layout: dict):
        made = [BUILDERS[thing["kind"]](scene, thing) for thing in layout["things"]]
        if layout["scenario"] == SCENARIO_WITH_FALLEN_SHELF:
            made.append(FallenShelf(scene))
        if "graffiti" in layout:
            made.append(Graffiti(scene, layout["graffiti"]))
        if "entrance_sign" in layout.get("protest", {}):
            entrance_sign.build(scene, layout["protest"]["entrance_sign"])
        self.changing = [thing for thing in made if thing is not None]

    def show(self, state: dict) -> None:
        """Doors open or shut, items on their shelves or gone, as the state says."""
        for thing in self.changing:
            thing.show(state)

    def play(self, shot: dict, clock) -> None:
        """The same over a whole shot: each entry of shot["changes"] takes effect at its time."""
        for thing in self.changing:
            thing.play(shot, clock)
