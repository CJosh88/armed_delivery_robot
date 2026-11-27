"""
The arm of a door closer: two links between the spindle of the closer's body,
which rides on the leaf, and a shoe fixed under the head of the frame. Closed,
the links lie folded along the door; as the leaf swings they open out like an
elbow. Where the elbow is follows from the two link lengths alone.
"""

import math

import bpy

from in_blender.warehouse.things import materials
from in_blender.warehouse.things.shapes import Shape

MAIN_LINK, FORE_LINK = 0.30, 0.14
LINK_WIDTH, LINK_THICKNESS = 0.022, 0.006
SHOE_SIZE = (0.05, 0.03, 0.026)


def elbow_between(spindle: tuple, shoe: tuple, main: float = MAIN_LINK, fore: float = FORE_LINK) -> tuple[float, float]:
    """Where two links of those lengths meet, on the user's side of the line from spindle to shoe (plan view)."""
    across_x, across_y = shoe[0] - spindle[0], shoe[1] - spindle[1]
    apart = math.hypot(across_x, across_y)
    along = (main ** 2 - fore ** 2 + apart ** 2) / (2 * apart)
    aside = math.sqrt(max(main ** 2 - along ** 2, 0.0))
    unit_x, unit_y = across_x / apart, across_y / apart
    return spindle[0] + along * unit_x + aside * unit_y, spindle[1] + along * unit_y - aside * unit_x


class CloserArm:
    def __init__(self, doorway: bpy.types.Object, hinge: tuple, spindle_on_leaf: tuple, shoe: tuple):
        """hinge and shoe are places in the doorway's frame, the shoe's being the point under the frame's
        head that it hangs from; spindle_on_leaf is the top of the closer's spindle in the leaf's frame."""
        self.hinge, self.spindle_on_leaf, self.shoe = hinge, spindle_on_leaf, shoe
        steel = materials.zinc()
        self.main = link("closer arm", MAIN_LINK, doorway, steel)
        self.fore = link("closer rod", FORE_LINK, doorway, steel)
        self.fore.location = (shoe[0], shoe[1], spindle_on_leaf[2] - LINK_THICKNESS)
        block = Shape("closer shoe")
        block.box((shoe[0], shoe[1], shoe[2] - SHOE_SIZE[2] / 2), SHOE_SIZE, steel)
        block.finish(doorway, rounding=0.001)

    def follow(self, leaf_degrees: float) -> None:
        """Sets both links for a leaf swung that far open."""
        turn = math.radians(leaf_degrees)
        x, y, z = self.spindle_on_leaf
        spindle = (self.hinge[0] + x * math.cos(turn) - y * math.sin(turn),
                   self.hinge[1] + x * math.sin(turn) + y * math.cos(turn))
        elbow = elbow_between(spindle, self.shoe)
        self.main.location = (*spindle, z)
        self.main.rotation_euler.z = math.atan2(elbow[1] - spindle[1], elbow[0] - spindle[0])
        self.fore.rotation_euler.z = math.atan2(elbow[1] - self.shoe[1], elbow[0] - self.shoe[0])

    def key(self, frame: int) -> None:
        self.main.keyframe_insert("location", frame=frame)
        for part in (self.main, self.fore):
            part.keyframe_insert("rotation_euler", frame=frame)


def link(name: str, length: float, parent: bpy.types.Object, material: bpy.types.Material) -> bpy.types.Object:
    """A flat bar lying along its own x from its origin, which is the joint it turns about."""
    shape = Shape(name)
    shape.box((length / 2, 0.0, LINK_THICKNESS / 2), (length + LINK_WIDTH, LINK_WIDTH, LINK_THICKNESS), material)
    return shape.finish(parent, rounding=0.001)
