"""
The attacker leaving along the way out that the cue gives. He turns to it,
starts as the library's recorded start of a walk or a run has him start, the
stride and the speed growing together, and goes on at the pace of its loop,
whose steps keep to the ground covered. Let go of by the robot, he first backs
off two steps.

The way out is a list of cell middles, with square corners. He takes it
through the middles of the sides the cells share, leaves out every one of
those he can pass by in a straight line without leaving the cells of the way,
which are free, and rounds what corners are left. He starts from where he
stands, and looks where he is going.
"""

import math

from mathutils import Quaternion, Vector

from in_blender.acting import on_guard, stepping
from in_blender.acting.on_guard import ball_of, feet_of
from in_blender.acting.stepping import RIGHT, heading_of, level
from in_blender.acting.take import Movement, on_cue
from in_blender.motion import biped
from in_blender.motion.library import Clip
from in_blender.motion.path_walk import Path
from in_blender.motion.pose import UP, Placement, Pose
from in_blender.motion.sequence import follow_on
from in_blender.motion.skeleton import Skeleton

# Each gait: its start, the frames of the start from which he sets off and at which the loop takes over, its
# loop, and the degrees he turns at most while he sets off; what is beyond that he turns on the spot first.
# The recorded walker stands for a moment before his first step. The recorded start of a run is a sprint's,
# and ends faster than the recorded run goes: so the run takes over earlier.
GAITS = {"walk": ("walk_start", 8, 45, "walk_loop", 100.0), "run": ("run_start", 0, 23, "run_loop", 150.0)}
KEEPS_UP = (0.9, 1.15)          # how much slower or faster than recorded a loop goes at most, to go on at the speed of its start
STARTS_ON = RIGHT               # the foot both starts keep down through their first step
QUARTER_TURNS = {True: "turn_left_90", False: "turn_right_90"}
TURNS_AT_PACE = 1.15            # a man who is leaving turns a little quicker than the recorded one
TURNS_OVER, GOES_ON_OVER, BACKS_OFF_OVER = 6, 4, 6      # frames of the fades into a turn, from a start into its loop, into backing off
SETS_OFF_IN = 0.5               # seconds in which he goes over from how he stood into the start, turning to the way
ROUNDED = 3                     # how many times every corner of the way is cut
KEEPS_CLEAR_BY = 0.15           # metres he keeps from the edge of the cells of the way
BACKS_OFF = (10.0, 40.0)        # the frames of the library's walk backwards that are its first two steps
LOOKS_AHEAD, EYE_HEIGHT = 3.0, 1.5      # metres along the way, and above the floor: where he looks as he goes
DROPS_BAT_AFTER = 0.35          # seconds into the cue at which a bat he leaves behind is let go: his arms have come down by then


def leaves(actor, cue: dict, following: dict | None) -> None:
    """Any cue with a way out ("path"): backs off first if the cue's name says so, then turns to the way and goes."""
    take, skeleton = actor.take, actor.skeleton
    if cue["name"].startswith("backs_away"):
        take.hold(actor.around.let_go_before(cue["start"]) or cue["start"])     # he backs off the moment the jaws open
        back_off(actor)
    else:
        on_guard.wait(actor, cue["from"], cue["start"])
    start_name, sets_off_in, hands_over, loop_name, turns_at_most = GAITS["walk" if "walks" in cue["name"] else "run"]
    start, loop = actor.library[start_name], actor.library[loop_name]
    cells = [Vector((*point, 0.0)) for point in cue["path"]]
    turn_towards(actor, cells[1], turns_at_most)
    stood, sets_off = take.poses[-1], take.seconds
    start, stands_on = stepping.leading_off(skeleton, start, stood, cells[1] - level(stood.hips_position), STARTS_ON)
    route = Path(the_way(skeleton, stood, start, stands_on, cells))
    started = sets_off - sets_off_in / actor.fps         # when the start would have begun, had he taken all of it
    starting = stepping.setting_off(skeleton, stood, along(start, route, started, actor.fps), sets_off, stands_on, SETS_OFF_IN,
                                    stepping.carrying_on(take))
    at_speed = started + hands_over / actor.fps
    covered = start.poses[hands_over].hips_position.x
    speed = (covered - start.poses[hands_over - 1].hips_position.x) * actor.fps
    ahead = lambda seconds: route.point(covered + speed * (seconds - at_speed) + LOOKS_AHEAD) + Vector((0.0, 0.0, EYE_HEIGHT))
    take.play(starting, min(at_speed, cue["end"]), both_hands=False, looks_at=ahead)
    going_on = looping(loop, route, at_speed, actor.fps, covered, speed, in_step_with(skeleton, loop, start.poses[hands_over]))
    take.play(going_on, cue["end"], GOES_ON_OVER, both_hands=False, looks_at=ahead)


def back_off(actor) -> None:
    take, clip = actor.take, actor.library["back_away"]
    first, last = BACKS_OFF
    until = take.seconds + (last - first) / actor.fps
    placement = follow_on(actor.skeleton, take.poses[-1], clip.pose_at(first))
    backing = on_cue(clip, placement, [(take.seconds, first), (until, last)])
    take.play(backing, until, BACKS_OFF_OVER, both_hands=False, looks_at=actor.around.camera)


def turn_towards(actor, point: Vector, turns_at_most: float) -> None:
    """Turns on the spot, a recorded quarter turn at a time, until what is left to turn towards
    that point of the floor is no more than so many degrees: what he can turn in his first step."""
    take, skeleton = actor.take, actor.skeleton
    to_go = heading_of(point - level(take.poses[-1].hips_position)) - skeleton.heading(take.poses[-1])
    to_go = math.degrees((to_go + math.pi) % (2 * math.pi) - math.pi)
    while abs(to_go) > turns_at_most:
        clip = actor.library[QUARTER_TURNS[to_go > 0.0]]
        began, turned = take.seconds, take.seconds + clip.last / (actor.fps * TURNS_AT_PACE)
        placement = follow_on(skeleton, take.poses[-1], clip.poses[0])
        take.play(on_cue(clip, placement, [(began, 0.0), (turned, clip.last)]), turned, TURNS_OVER, both_hands=False, looks_at=None)
        to_go -= clip.turns


def the_way(skeleton: Skeleton, stood: Pose, start: Clip, stands_on: biped.Leg, cells: list[Vector]) -> list[tuple[float, float]]:
    """The way out as he takes it: from where the start of his walk or run has to begin for the
    foot it stands on to be the foot he stands on, by the straightest line that stays in the cells
    of the way, to the last cell, with its corners rounded."""
    sides = [(cell + following) / 2 for cell, following in zip(cells, cells[1:])]
    his_foot, its_foot = (ball_of(skeleton, stands_on, feet_of(skeleton, pose)[stands_on]) for pose in (stood, start.poses[0]))
    begins = level(stood.hips_position)
    for _ in range(2):          # which way it heads decides where it begins, and the other way round
        through = straightened([begins, *sides, cells[-1]], cells)
        heads = Quaternion(UP, heading_of(through[1] - begins))
        begins = level(his_foot - heads @ its_foot)
    return [(point.x, point.y) for point in rounded(straightened([begins, *sides, cells[-1]], cells), ROUNDED)]


def straightened(points: list[Vector], cells: list[Vector]) -> list[Vector]:
    """The line through the points without those it can do without: from each point it keeps, it
    goes straight to the furthest point it can reach without leaving the cells."""
    kept = [points[0]]
    while kept[-1] is not points[-1]:
        ahead = points[index_of(points, kept[-1]) + 1:]
        within_reach = [point for point in ahead if stays_in(cells, kept[-1], point)]
        kept.append(within_reach[-1] if within_reach else ahead[0])
    return kept


def index_of(points: list[Vector], wanted: Vector) -> int:
    return next(index for index, point in enumerate(points) if point is wanted)


def stays_in(cells: list[Vector], start: Vector, end: Vector) -> bool:
    """Whether someone going straight from one point to the other stays in the cells, which are a
    metre square: he and the room he keeps to either side."""
    steps = max(2, round((end - start).length / 0.05))
    aside = Vector((start.y - end.y, end.x - start.x, 0.0)).normalized() * KEEPS_CLEAR_BY
    in_a_cell = lambda point: any(abs(point.x - cell.x) <= 0.5 and abs(point.y - cell.y) <= 0.5 for cell in cells)
    on_the_line = (start.lerp(end, step / steps) for step in range(1, steps))
    return all(in_a_cell(point + aside) and in_a_cell(point - aside) for point in on_the_line)


def rounded(points: list[Vector], times: int) -> list[Vector]:
    """The line through the points with every corner cut, so many times over: its ends stay."""
    for _ in range(times):
        cut = [point for before, after in zip(points, points[1:]) for point in (before.lerp(after, 0.25), before.lerp(after, 0.75))]
        points = [points[0], *cut, points[-1]]
    return points


def along(clip: Clip, route: Path, began: float, fps: int) -> Movement:
    """A clip that travels along +X, from the moment it began, taken along the way: each pose is
    put where the ground its hips have covered by then puts it."""
    def movement(seconds: float) -> Pose:
        pose = clip.pose_at((seconds - began) * fps)
        covered = pose.hips_position.x
        there = Placement(Quaternion(UP, route.heading(covered)), route.point(covered))
        return there.of(Pose(pose.rotations, Vector((0.0, pose.hips_position.y, pose.hips_position.z)), pose.hips_orientation))
    return movement


def looping(clip: Clip, route: Path, began: float, fps: int, covered: float, speed: float, first_frame: int) -> Movement:
    """A looping walk or run from the moment it began, taken on along the way from so many metres
    along it, at the speed he has by then as nearly as the loop keeps up with it: the clip turns
    over once per stride of ground covered."""
    stride = clip.travel.length
    clip_heads = math.atan2(clip.travel.y, clip.travel.x)
    own_speed = stride * fps / clip.last
    speed = min(max(speed, own_speed * KEEPS_UP[0]), own_speed * KEEPS_UP[1])

    def movement(seconds: float) -> Pose:
        further = speed * (seconds - began)
        there = Placement(Quaternion(UP, route.heading(covered + further) - clip_heads), route.point(covered + further))
        return there.of(clip.pose_in_place(first_frame + further / stride * clip.last))
    return movement


def in_step_with(skeleton: Skeleton, loop: Clip, pose: Pose) -> int:
    """The frame of a loop in which the legs are most nearly where the pose has them: where the
    loop can take over from a start without a stumble."""
    def legs(of: Pose) -> list[Vector]:
        return [foot.ankle - of.hips_position for foot in feet_of(skeleton, of).values()]
    wanted = legs(pose)
    return min(range(loop.last), key=lambda frame: sum((leg - other).length for leg, other in zip(legs(loop.poses[frame]), wanted)))
