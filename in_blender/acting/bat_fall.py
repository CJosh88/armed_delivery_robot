"""
The bat let go of in a shot: it falls from the hand, hits the floor beside
whoever dropped it, and skids to rest where People lays a dropped bat, turning
all the way to how it will lie. Keyed on every frame, like everything else
that moves.
"""

import math

from mathutils import Vector

from in_blender.motion.pose import eased

GRAVITY = 9.81
SKIDS_FOR = 0.4                 # seconds from hitting the floor to lying still
LANDS_ASIDE = 0.2               # metres clear of the straight way to where it will lie, on the side away from his feet
HOPS = 0.04                     # metres it comes off the floor again after hitting it


def key(people, bat, lies_at: list[float], dropped_by: Vector, let_go_frame: float, fps: int,
        lands_aside: float = LANDS_ASIDE) -> None:
    """Keys the bat's way from where the hand has just let go of it, at let_go_frame, to where it
    lies. dropped_by is the spot of the floor whoever dropped it stands on, which its way bends
    away from by lands_aside metres."""
    thing = bat.object
    start, start_turn = thing.matrix_world.translation.copy(), thing.matrix_world.to_quaternion()
    people.lay_bat(lies_at)
    end, end_turn = thing.matrix_world.translation.copy(), thing.matrix_world.to_quaternion()
    falls_for = math.sqrt(2.0 * max(start.z - end.z, 0.0) / GRAVITY)
    takes = falls_for + SKIDS_FOR
    past = beside(start, end, dropped_by, lands_aside)
    turned = thing.rotation_euler.copy()
    for step in range(1, math.ceil(takes * fps) + 1):
        seconds = min(step / fps, takes)
        thing.location = place_at(seconds, start, past, end, falls_for, takes)
        turned = start_turn.slerp(end_turn, eased(seconds / takes)).to_euler(thing.rotation_mode, turned)
        thing.rotation_euler = turned
        for value in ("location", "rotation_euler"):
            thing.keyframe_insert(value, frame=let_go_frame + step)
    straight_lines_from(thing, let_go_frame)


def beside(start: Vector, end: Vector, dropped_by: Vector, lands_aside: float) -> Vector:
    """A point the bat's way along the floor bends past: half way, pushed aside from whoever dropped it."""
    half_way = (start + end) / 2
    along = Vector((end.x - start.x, end.y - start.y, 0.0)).normalized()
    aside = Vector((-along.y, along.x, 0.0))
    if aside.dot(half_way - dropped_by) < 0.0:
        aside.negate()
    return half_way + aside * 2.0 * lands_aside         # a curve passes half as far out as the point it bends towards


def place_at(seconds: float, start: Vector, past: Vector, end: Vector, falls_for: float, takes: float) -> Vector:
    """Where the bat is so long after it was let go: along the floor it sets off quickly and slows
    to a stop; in height it falls freely, hops once, and lies."""
    gone = 1.0 - (1.0 - seconds / takes) ** 2
    place = (1.0 - gone) ** 2 * start + 2.0 * gone * (1.0 - gone) * past + gone ** 2 * end
    if seconds < falls_for:
        place.z = start.z - 0.5 * GRAVITY * seconds ** 2
    else:
        skidded = (seconds - falls_for) / (takes - falls_for)
        place.z = end.z + HOPS * math.sin(math.pi * min(1.0, 2.0 * skidded)) if skidded < 0.5 else end.z
    return place


def straight_lines_from(thing, frame: float) -> None:
    """The keys from that frame on are joined by straight lines: they are one to a frame already."""
    for curve in thing.animation_data.action.fcurves:
        if curve.data_path in ("location", "rotation_euler"):
            for point in curve.keyframe_points:
                if point.co.x >= frame:
                    point.interpolation = "LINEAR"
