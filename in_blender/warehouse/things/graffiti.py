"""
The piece being sprayed on the hall's wall (the layout's "graffiti", made by
src/graffiti_state.py), as far as it has got at each moment.

It is not a picture hung on the wall. Each can's paint is laid into the wall's
own material on a canvas where the piece is (on_wall.py), so the bricks and
their joints still show under it, and one number says how much of the making
is done: paint sprayed after that moment is not there yet. Paint just sprayed
is still wet and shines.

Against the foot of the wall stand the cans he is not using.
"""

import bpy

from in_blender.people.spray_can import spare_can
from in_blender.warehouse.things.on_wall import WallCanvas
from in_blender.warehouse.things.sprayed import SPRAY, Coat

DRIES_OVER = 0.12               # the share of the making after which paint has lost its shine
WET, DRY = 0.18, 0.5            # roughness of the paint
# Where the spare cans stand: metres along the wall from the piece's left edge, and which paint each is.
SPARE_CANS = [(-0.02, "outline"), (0.07, "accent"), (0.80, "fill")]
CAN_FROM_WALL = 0.06


class Graffiti:
    def __init__(self, scene: bpy.types.Scene, piece: dict):
        self.canvas = WallCanvas(piece["width"], piece["height"])
        self.canvas.place(piece["origin"], piece["along"], piece["faces"])
        for number, (paint, colour) in enumerate(piece["paints"].items()):
            coat = Coat(piece["width"], piece["height"], seed=number, edge=SPRAY)
            for stroke in piece["strokes"]:
                if stroke["paint"] == paint:
                    coat.spray(stroke)
            self.canvas.lay_on(f"graffiti {paint}", coat, colour, WET, DRY, DRIES_OVER)
        stand_spare_cans(scene, piece)

    def show(self, state: dict) -> None:
        self.canvas.show(state["paint"])

    def play(self, shot: dict, clock) -> None:
        """The piece grows evenly from each change of the shot to the next."""
        self.key(shot["start"], 1)
        for change in shot["changes"]:
            self.key(change, clock.frame_at(change["at"]))

    def key(self, state: dict, frame: float) -> None:
        self.show(state)
        self.canvas.key(frame)


def stand_spare_cans(scene: bpy.types.Scene, piece: dict) -> None:
    (x, y, _), (along_x, along_y), (faces_x, faces_y) = piece["origin"], piece["along"], piece["faces"]
    for along, paint in SPARE_CANS:
        place = (x + along * along_x + CAN_FROM_WALL * faces_x, y + along * along_y + CAN_FROM_WALL * faces_y)
        spare_can(scene, place, piece["paints"][paint])
