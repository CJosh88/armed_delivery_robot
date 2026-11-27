"""
The shelf of the scream scenario: a light steel shelf unit lying across the legs
of the person trapped in the staff room, and standing beside them once the
robot has lifted it off (the state's "shelf_lifted").

No layout lists it, because to the world it is part of the trapped person. It
is placed by that person as the state gives them: lying with their head at
their position and their legs a cell further along the way they face.
"""

import math

import bpy

from in_blender.warehouse.measures import CELL
from in_blender.warehouse.things import materials
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE
from in_blender.warehouse.things.shapes import Shape

WIDTH, DEPTH, HEIGHT = 0.7, 0.3, 1.0
POST, DECK = 0.03, 0.018
DECK_HEIGHTS = (0.06, 0.36, 0.67, 0.98)
LEGS_HEIGHT = 0.14                      # how high a person's shins hold the fallen unit off the floor
# Place and turn (degrees about x and y) of the unit's foot in the frame of the legs' cell, x along the legs.
FALLEN = ((0.0, FACE, LEGS_HEIGHT + DEPTH / 2), (90.0, 6.0))
STANDING = ((0.0, FACE - 0.02 - DEPTH / 2, 0.0), (0.0, 0.0))
LIFT_SECONDS = 1.2


class FallenShelf:
    def __init__(self, scene: bpy.types.Scene):
        self.cell = bpy.data.objects.new("fallen shelf cell", None)
        self.unit = bpy.data.objects.new("fallen shelf", None)
        for empty in (self.cell, self.unit):
            scene.collection.objects.link(empty)
        self.unit.parent = self.cell
        build_unit(self.unit)

    def show(self, state: dict) -> None:
        trapped = next((person for person in state.get("people", []) if person["pose"] == "trapped"), None)
        if trapped:
            turn = math.radians(trapped["yaw_degrees"])
            x, y = trapped["position"]
            self.cell.location = (x + CELL * math.cos(turn), y + CELL * math.sin(turn), 0.0)
            self.cell.rotation_euler = (0.0, 0.0, turn)
        self.pose(STANDING if state["shelf_lifted"] else FALLEN)

    def pose(self, pose: tuple) -> None:
        place, (about_x, about_y) = pose
        self.unit.location = place
        self.unit.rotation_euler = (math.radians(about_x), math.radians(about_y), 0.0)

    def play(self, shot: dict, clock) -> None:
        """The unit is stood up, or falls back, over a moment from each change of "shelf_lifted"."""
        was_lifted = shot["start"]["shelf_lifted"]
        for change in shot["changes"]:
            if change["shelf_lifted"] != was_lifted:
                self.key(FALLEN if change["shelf_lifted"] else STANDING, clock.frame_at(change["at"]))
                self.key(STANDING if change["shelf_lifted"] else FALLEN, clock.frame_at(change["at"] + LIFT_SECONDS))
            was_lifted = change["shelf_lifted"]

    def key(self, pose: tuple, frame: float) -> None:
        self.pose(pose)
        self.unit.keyframe_insert("location", frame=frame)
        self.unit.keyframe_insert("rotation_euler", frame=frame)


def build_unit(unit: bpy.types.Object) -> None:
    """Four angle posts and four decks, standing on the unit's origin with its front towards -y."""
    paint = materials.painted_steel("shelf unit paint", srgb(150, 152, 150), wear=0.5)
    shape = Shape("shelf unit")
    for side_x in (-1, 1):
        for side_y in (-1, 1):
            shape.box((side_x * (WIDTH - POST) / 2, side_y * (DEPTH - POST) / 2, HEIGHT / 2), (POST, POST, HEIGHT), paint)
    for height in DECK_HEIGHTS:
        shape.box((0.0, 0.0, height), (WIDTH - 0.004, DEPTH - 0.004, DECK), paint)
    shape.finish(unit)
