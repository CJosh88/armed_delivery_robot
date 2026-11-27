"""
The measurements the files of the building agree on, on top of those shared with
the things half in warehouse/measures.py. Metres, from the finished floor.
"""

from in_blender.warehouse.measures import DOOR_FRAME, DOOR_HEIGHT, HALL_CEILING

# The hole in the wall that a door's frame is fitted into is this high. It is a whole cell wide:
# the clear opening and the frame's two sides add up to exactly a metre.
OPENING_HEIGHT = DOOR_HEIGHT + DOOR_FRAME

RAFTER_DEPTH = 0.22
PURLIN_DEPTH = 0.12
DECK_HEIGHT = HALL_CEILING + RAFTER_DEPTH + PURLIN_DEPTH     # underside of the hall's roof deck
PARAPET_HEIGHT = 4.6        # top of the outer wall as seen from the street

INTO_WALL = 0.05            # how far floors and ceilings run on into the walls, so no crack can show
BELOW_FLOOR = 0.15          # how far walls go down past the floor, for the same reason and to stand in the road

PLINTH_HEIGHT, PLINTH_DEPTH = 0.11, 0.014       # the painted concrete upstand along the foot of the hall's walls
SKIRTING_HEIGHT, SKIRTING_DEPTH = 0.09, 0.012   # the skirting board of the plastered rooms
DADO_HEIGHT = 1.25          # where the darker paint of a wall's lower band ends

# Nothing that is not a thing of the layout may reach further from a wall than this, below HEAD_ROOM.
CLEAR_OF_WALL = 0.15
HEAD_ROOM = 2.2
