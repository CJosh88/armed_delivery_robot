"""
The four doors. Each stands in a doorway through a wall a metre thick: a steel
frame at the end of the passage the door is used from, and in it a steel leaf,
set back from the wall's face, that is pushed open and swings a quarter turn
into the passage, where it leaves the robot room to pass.

The leaf carries the door's sign, a lever handle, a kick plate and a closer.
The staff door has a card reader on the wall beside it; the exit door has a
push bar instead of a handle and a small wired-glass window. Which is which is
told from the door's name.
"""

import math

import bpy

from in_blender.warehouse.measures import DOOR_FRAME, DOOR_HEIGHT, DOOR_SET_BACK, DOOR_WIDTH
from in_blender.warehouse.things import card_reader, door_hardware, materials, signs
from in_blender.warehouse.things.door_closer import CloserArm
from in_blender.warehouse.things.materials import srgb
from in_blender.warehouse.things.placing import FACE, frame_of, pivot
from in_blender.warehouse.things.shapes import Shape

LEAF_THICKNESS = 0.045
SIDE_GAP, FLOOR_GAP = 0.003, 0.008              # between the leaf and the frame, and under the leaf
LEAF_WIDTH, LEAF_TOP = DOOR_WIDTH - 2 * SIDE_GAP, DOOR_HEIGHT - SIDE_GAP
PUSHED_FACE = -LEAF_THICKNESS                   # y of the face that is pushed, in the leaf's frame (see door_hardware.py)
# The leaf turns about its far corner on the user's left.
HINGE = (-DOOR_WIDTH / 2 + SIDE_GAP, -FACE + DOOR_SET_BACK + LEAF_THICKNESS, 0.0)
STOP = 0.014                                    # how far the frame reaches in over the edges of the leaf's pushed face
FRAME_DEPTH, FRAME_PROUD = 0.15, 0.006          # along the passage, and how far it stands out of the wall
HINGE_HEIGHTS, HINGE_LENGTH, HINGE_RADIUS = (0.25, 1.05, 1.83), 0.1, 0.007
SIGN_HEIGHT = 1.27                              # a little lower than the earlier renderer's 1.35: the leaf is nearer the camera
WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_CENTRE = 0.30, 0.27, 1.775
SHOE_FROM_HINGE, SHOE_BEFORE_LEAF = 0.36, 0.035     # where the closer's arm is fixed under the frame's head
SWING_SECONDS, OPEN_DEGREES = 1.0, 90.0
LEAF_PAINT, EXIT_LEAF_PAINT, FRAME_PAINT = srgb(126, 141, 150), srgb(72, 96, 84), srgb(56, 60, 64)


class Door:
    def __init__(self, scene: bpy.types.Scene, thing: dict):
        self.cell = thing["cell"]
        doorway = frame_of(scene, thing)
        build_frame(doorway)
        self.hinge = pivot("door hinge", doorway, HINGE)
        leaf, spindle = build_leaf(self.hinge, is_exit="exit" in thing["name"])
        signs.sign("door", thing["sign"], leaf, (LEAF_WIDTH / 2, PUSHED_FACE, SIGN_HEIGHT))
        shoe = (HINGE[0] + SHOE_FROM_HINGE, -FACE + DOOR_SET_BACK - SHOE_BEFORE_LEAF, DOOR_HEIGHT - STOP)
        self.closer = CloserArm(doorway, HINGE, spindle, shoe)
        self.reader = card_reader.CardReader(doorway) if "staff" in thing["name"] else None

    def show(self, state: dict) -> None:
        is_open = self.cell in state["open_doors"]
        self.swing(OPEN_DEGREES if is_open else 0.0)
        if self.reader:
            self.reader.show(unlocked=is_open)

    def swing(self, degrees: float) -> None:
        self.hinge.rotation_euler.z = math.radians(degrees)
        self.closer.follow(degrees)

    def play(self, shot: dict, clock) -> None:
        """Swings the leaf from each moment at which the shot's changes have this door open or shut again."""
        was_open = self.cell in shot["start"]["open_doors"]
        for change in shot["changes"]:
            is_open = self.cell in change["open_doors"]
            if is_open != was_open:
                self.key_swing(clock, change["at"], was_open, is_open)
            was_open = is_open

    def key_swing(self, clock, seconds: float, was_open: bool, is_open: bool) -> None:
        """Every frame of one swing is keyed, because the closer's arm does not move evenly with the leaf."""
        start, end = clock.frame_at(seconds), clock.frame_at(seconds + SWING_SECONDS)
        for frame in range(math.floor(start), math.ceil(end) + 1):
            done = eased(min(max((frame - start) / (end - start), 0.0), 1.0))
            self.swing(OPEN_DEGREES * (done if is_open else 1.0 - done))
            self.hinge.keyframe_insert("rotation_euler", frame=frame)
            self.closer.key(frame)
        if self.reader:
            self.reader.key(math.floor(start), unlocked=was_open)
            self.reader.key(math.floor(start) + 1, unlocked=is_open)


def eased(share: float) -> float:
    """A push that gets the leaf going quickly and lets it run out against its closer."""
    return 1.0 - (1.0 - share) ** 2.5


def build_frame(doorway: bpy.types.Object) -> None:
    """Jambs and head with the stop the leaf closes against, and the hinges on the far side. The threshold
    under the leaf is the building's, with the floor."""
    paint = materials.painted_steel("door frame paint", FRAME_PAINT)
    shape = Shape("door frame")
    near, far = -FACE - FRAME_PROUD, -FACE - FRAME_PROUD + FRAME_DEPTH
    stop_far = -FACE + DOOR_SET_BACK - SIDE_GAP
    outer_height = DOOR_HEIGHT + DOOR_FRAME
    for side in (-1, 1):
        shape.box((side * (DOOR_WIDTH + DOOR_FRAME) / 2, (near + far) / 2, outer_height / 2),
                  (DOOR_FRAME, FRAME_DEPTH, outer_height), paint)
        shape.box((side * (DOOR_WIDTH - STOP) / 2, (near + stop_far) / 2, DOOR_HEIGHT / 2),
                  (STOP, stop_far - near, DOOR_HEIGHT), paint)
    shape.box((0.0, (near + far) / 2, DOOR_HEIGHT + DOOR_FRAME / 2), (DOOR_WIDTH, FRAME_DEPTH, DOOR_FRAME), paint)
    shape.box((0.0, (near + stop_far) / 2, DOOR_HEIGHT - STOP / 2), (DOOR_WIDTH, stop_far - near, STOP), paint)
    for height in HINGE_HEIGHTS:
        shape.bar((HINGE[0], HINGE[1], height - HINGE_LENGTH / 2), (HINGE[0], HINGE[1], height + HINGE_LENGTH / 2),
                  HINGE_RADIUS, materials.zinc(), sides=12)
    shape.finish(doorway)


def build_leaf(hinge: bpy.types.Object, is_exit: bool) -> tuple[bpy.types.Object, tuple]:
    """The leaf with its hardware, hung on the hinge. Returns it and the top of its closer's spindle."""
    paint = (materials.painted_steel("exit door paint", EXIT_LEAF_PAINT) if is_exit
             else materials.painted_steel("door paint", LEAF_PAINT))
    shape = Shape("door leaf")
    middle = (LEAF_WIDTH / 2, -LEAF_THICKNESS / 2, (FLOOR_GAP + LEAF_TOP) / 2)
    size = (LEAF_WIDTH, LEAF_THICKNESS, LEAF_TOP - FLOOR_GAP)
    window = (LEAF_WIDTH / 2, -LEAF_THICKNESS / 2, WINDOW_CENTRE)
    if is_exit:
        shape.panel_with_opening(middle, size, (window[0], window[2]), (WINDOW_WIDTH, WINDOW_HEIGHT), paint)
        door_hardware.window_beads(shape, window, WINDOW_WIDTH, WINDOW_HEIGHT, LEAF_THICKNESS)
        door_hardware.push_bar(shape, LEAF_WIDTH, PUSHED_FACE)
    else:
        shape.box(middle, size, paint)
        door_hardware.lever_handle(shape, LEAF_WIDTH, PUSHED_FACE, outward=-1.0)
    door_hardware.lever_handle(shape, LEAF_WIDTH, 0.0, outward=1.0)
    door_hardware.kick_plate(shape, LEAF_WIDTH, PUSHED_FACE, FLOOR_GAP)
    spindle = door_hardware.closer_body(shape, PUSHED_FACE, LEAF_TOP)
    leaf = shape.finish(hinge)
    if is_exit:
        door_hardware.glazing(leaf, window, WINDOW_WIDTH, WINDOW_HEIGHT)
    return leaf, spindle
