"""
Standing on guard: the stance the attacker stands in whenever he has the bat,
over the worker and facing the robot alike. It is the library's bat_ready,
played as the stretch of it that goes round (on_guard), so that he rocks and
shifts in it for as long as he stands; without the bat he stands as anyone
does (idle_stand).

The stance is taken up where his hips are, over a given spot, or exactly where
it is placed. A foot that is already near to where it has it stays where it
is, since nobody shuffles to stand as he stood; a foot that is not steps
there. Placed where the beating stands (standing_over.py), as when he has
walked back to the worker, he sets both feet as the beating has them. He goes over
into the stance from what he was doing, which carries on underneath meanwhile,
and the feet that step do so one after the other, the one that will carry less
of him first, so that one of them is always down. That is the take's own fade
(motion/crossfade.py) done here instead, because a fade steps both feet at
once, which is a hop, and lets a foot that stays drift. After that the feet
stay on their footing while the body above them moves. The footing is the
feet as they are, let down until the ball or the heel of each is on the floor,
not flattened: the stance has the heel of its back foot off the floor, and a
leg made to reach down to a flat foot is a leg held straight.

The stance is a wide one, and low because it is wide. On feet that kept their
place nearer together he stands as much taller as leaves his legs bent as the
stance has them: at its own height he would be squatting.
"""

from math import atan2, cos, degrees, pi, radians, sin, sqrt

from mathutils import Quaternion, Vector

from in_blender.acting.planted_feet import Footing, stood_on
from in_blender.acting.take import Movement
from in_blender.motion import biped
from in_blender.motion.crossfade import SAME_PLACE_WITHIN
from in_blender.motion.pose import UP, Placement, Pose, eased, mix
from in_blender.motion.skeleton import Skeleton

WITH_THE_BAT, EMPTY_HANDED = "on_guard", "idle_stand"
KEEPS_A_FOOT_WITHIN = 0.25      # metres from where the stance would have it
SETTLES_OVER = 8                # frames in which he goes over into the stance, unless stepping or turning there takes him longer
STEP_TAKES, LIFTS_FOOT = 6, 0.05    # frames a foot takes at least to step to where the stance has it, and the metres it is lifted
TURNS_A_FRAME = 8.0             # degrees he turns into the stance in a frame, on average, at most
# The stance leans in over its front foot. For its feet to be either side of the middle of his
# cell, clear of a wall half a metre behind it, his hips are this far nearer to what he faces.
HIPS_AHEAD_OF_HIS_PLACE = 0.05  # metres
# Squaring up to the robot he keeps his hips this far from its middle, where its camera is: the
# stance leans in a quarter of a metre, and a head nearer than that fills the picture or blacks it out.
KEEPS_OFF_THE_ROBOT = 0.75      # metres
ARMS = tuple(bone for arm in biped.ARMS for bone in (arm.upper, arm.forearm, arm.twist, arm.hand))


class Standing:
    def __init__(self, actor, yaw_degrees: float, has_bat: bool = True, hips: Vector | None = None, over: int = SETTLES_OVER,
                 placed: Placement | None = None):
        """Takes up the stance facing that way (0 is along +X), with the hips over that spot of the
        floor: where the actor's take has them, if none is given. Or takes it up exactly where it
        is placed, on the feet of its first frame: the beating's stand (standing_over.py)."""
        take, skeleton = actor.take, actor.skeleton
        self.skeleton, self.fps, self.since = skeleton, actor.fps, take.seconds
        self.clip = actor.library[WITH_THE_BAT if has_bat else EMPTY_HANDED]
        self.was, self.carried_on = take.poses[-1], take.sequence.carry_on
        was = self.was
        stands_over = was.hips_position if hips is None else hips
        turn = placed.turn if placed else Quaternion(UP, radians(yaw_degrees))
        self.begins_at = self.frame_nearest(skeleton.heading(was) - turn.to_euler().z)
        its_hips = turn @ self.clip.poses[self.begins_at].hips_position
        self.placement = placed or Placement(turn, Vector((stands_over.x - its_hips.x, stands_over.y - its_hips.y, 0.0)))
        begins = self.loose(self.since)
        stands_on = as_placed(actor, placed) if placed else begins
        its_own, self.his = (let_down(skeleton, feet_of(skeleton, pose)) for pose in (stands_on, was))
        off_by = {leg: (its_own[leg].ankle - self.his[leg].ankle).length for leg in biped.LEGS}
        # Placed, he sets both feet: the beating would move a foot it found beside its place (crossfade.py).
        keeps_within = SAME_PLACE_WITHIN if placed else KEEPS_A_FOOT_WITHIN
        self.feet = {leg: self.his[leg] if off_by[leg] < keeps_within else its_own[leg] for leg in biped.LEGS}
        # The feet that step, in turn: first the one further from where his hips will be.
        from_his_hips = lambda leg: (self.his[leg].ankle.xy - begins.hips_position.xy).length
        self.steps = sorted((leg for leg in biped.LEGS if self.feet[leg] is not self.his[leg]), key=from_his_hips, reverse=True)
        self.turns = (skeleton.heading(begins) - skeleton.heading(was) + pi) % (2 * pi) - pi
        self.goes_over_in = max(over, STEP_TAKES * len(self.steps), degrees(abs(self.turns)) / TURNS_A_FRAME)    # frames
        self.taller_by = self.room_to_stand_taller(begins, its_own)

    def room_to_stand_taller(self, begins: Pose, its_own: dict[biped.Leg, Footing]) -> float:
        """How far the hips can come up before a leg is straighter on his footing than the stance
        has it on its own: nothing, unless both his feet stand nearer under him than the stance's."""
        position = self.skeleton.positions(self.skeleton.orientations(begins), begins.hips_position)
        room = []
        for leg in biped.LEGS:
            hip, stands = position[leg.thigh], self.feet[leg].ankle
            reaches, away = (its_own[leg].ankle - hip).length, (stands.xy - hip.xy).length
            room.append(sqrt(max(reaches ** 2 - away ** 2, 0.0)) - (hip.z - stands.z))
        return max(0.0, min(room))

    def frame_nearest(self, heading: float) -> int:
        """The frame of the stance in which the hips are turned most nearly that far from straight
        ahead, in radians: where it is taken up, so that someone who stands in it already goes on as he was."""
        off_by = lambda frame: abs((self.skeleton.heading(self.clip.poses[frame]) - heading + pi) % (2 * pi) - pi)
        return min(range(self.clip.last), key=off_by)

    def loose(self, seconds: float) -> Pose:
        """The stance at a moment of the shot, before it is put on his feet."""
        return self.placement.of(self.clip.pose_at(self.begins_at + (seconds - self.since) * self.fps))

    def at(self, seconds: float) -> Pose:
        return self.on_his_feet(self.loose(seconds), seconds)

    def coming_round_by(self, moment: float) -> Movement:
        """The stance on his feet, timed afresh for its round to begin at that moment of the shot:
        he is then as the beating has him between blows, wherever the round had got to."""
        first_at = lambda seconds: self.placement.of(self.clip.pose_at((seconds - moment) * self.fps))
        return lambda seconds: self.on_his_feet(first_at(seconds), seconds)

    def on_his_feet(self, loose: Pose, seconds: float) -> Pose:
        """A pose that stands as the stance does, as he has it at that moment: on his feet as they
        then are, and while he is still taking the stance up, as far gone over into it from what he was doing."""
        loose = Pose(loose.rotations, loose.hips_position + Vector((0.0, 0.0, self.taller_by)), loose.hips_orientation)
        frames = (seconds - self.since) * self.fps
        gone = frames / self.goes_over_in
        if gone >= 1.0:
            return stood_on(self.skeleton, loose, self.feet)
        pose = part_way_into(self.skeleton, self.was, self.carried_on(frames), loose, eased(max(0.0, gone)), self.turns)
        return stood_on(self.skeleton, pose, self.feet_after(gone * len(self.steps)))

    def feet_after(self, steps_done: float) -> dict[biped.Leg, Footing]:
        """Where his feet are when so many of their steps are done: each in its turn leaves the place
        where it stood, lifted, and comes down where the stance has it."""
        feet = dict(self.feet)
        for turn, leg in enumerate(self.steps):
            gone = eased(min(1.0, max(0.0, steps_done - turn)))
            feet[leg] = partway(self.his[leg], self.feet[leg], gone, LIFTS_FOOT * sin(pi * gone))
        return feet


def feet_of(skeleton: Skeleton, pose: Pose) -> dict[biped.Leg, Footing]:
    """Where the two feet of a pose are, each as it is: heel down or up."""
    orientation = skeleton.orientations(pose)
    position = skeleton.positions(orientation, pose.hips_position)
    return {leg: Footing(position[leg.foot], orientation[leg.foot], orientation[leg.toes]) for leg in biped.LEGS}


def let_down(skeleton: Skeleton, feet: dict[biped.Leg, Footing]) -> dict[biped.Leg, Footing]:
    """The feet lowered or raised, each as it lies, until its ball or its heel is on the floor:
    whichever of the two is the lower."""
    stands = {}
    for leg, foot in feet.items():
        ball_up_by = ball_of(skeleton, leg, foot).z - skeleton.head[leg.toes].z
        heel_up_by = foot.ankle.z - skeleton.head[leg.foot].z
        stands[leg] = Footing(foot.ankle - Vector((0.0, 0.0, min(ball_up_by, heel_up_by))), foot.foot, foot.toes)
    return stands


def ball_of(skeleton: Skeleton, leg: biped.Leg, foot: Footing) -> Vector:
    """Where the ball of a foot is: the joint of its toes."""
    return foot.ankle + foot.foot @ skeleton.rest[leg.foot].inverted() @ skeleton.segment(leg.foot, leg.toes)


def part_way_into(skeleton: Skeleton, was: Pose, carries_on: Pose, into: Pose, gone: float, turns: float) -> Pose:
    """Between what he was doing, as it carries on (gone 0), and a pose he goes over into (gone 1).
    Mixing the two takes every bone the shortest way from the one to the other as they are in that
    frame, and between two things that both move the shortest way can change sides from one frame
    to the next: he would flip over. So his hips turn the way round that he set out, `turns` being
    how far that was to begin with, in radians, and his arms go from where they were then (`was`)."""
    arms = {bone: was.rotations[bone] for bone in ARMS if bone in was.rotations}
    carries_on = Pose({**carries_on.rotations, **arms}, carries_on.hips_position, carries_on.hips_orientation)
    pose = mix(carries_on, into, gone)
    heads, will_head = skeleton.heading(carries_on), skeleton.heading(into)
    to_turn = (will_head - heads - turns + pi) % (2 * pi) - pi + turns
    leaning = lambda of, heading: Quaternion(UP, -heading) @ of.hips_orientation
    leans = leaning(carries_on, heads).slerp(leaning(into, will_head), gone)
    return Pose(pose.rotations, pose.hips_position, Quaternion(UP, heads + gone * to_turn) @ leans)


def partway(was: Footing, will_be: Footing, gone: float, lifted: float = 0.0) -> Footing:
    """A foot on its way from one footing (gone 0) to another (gone 1), so far off the floor."""
    lie = lambda first, second: first.to_quaternion().slerp(second.to_quaternion(), gone).to_matrix()
    ankle = was.ankle.lerp(will_be.ankle, gone) + Vector((0.0, 0.0, lifted))
    return Footing(ankle, lie(was.foot, will_be.foot), lie(was.toes, will_be.toes))


def hips_at(person: dict) -> Vector:
    """The spot of the floor his hips are over when he stands on guard where a state has him."""
    facing = radians(person["yaw_degrees"])
    ahead = Vector((cos(facing), sin(facing), 0.0)) * HIPS_AHEAD_OF_HIS_PLACE
    return Vector((*person["position"], 0.0)) + ahead


def as_placed(actor, placed: Placement) -> Pose:
    """The stance as he takes it up where it is placed: its first pose there."""
    return placed.of(actor.library[WITH_THE_BAT].poses[0])


def stand(actor, person: dict, until: float, looks_at=None, at_his_place: bool = False, over: int = SETTLES_OVER,
          hips: Vector | None = None, placed: Placement | None = None) -> Standing:
    """Has the actor stand facing the way the state has him, up to that moment of the shot: where
    he is, where the state has him, with his hips over a given spot, or exactly where the stance is
    placed, going over into the stance in so many frames, or as many as he needs to step and turn
    there. A moment that is already past leaves the take as it is."""
    has_bat = person.get("holds") == "bat"
    stands_over = hips_at(person) if at_his_place else hips
    standing = Standing(actor, person["yaw_degrees"], has_bat, stands_over, over, placed if has_bat else None)
    actor.take.play(standing.at, until, both_hands=has_bat, looks_at=looks_at)
    return standing


def wait(actor, person: dict, until: float) -> None:
    """Stands as the state has him standing, where he is, looking at what he looked at, until
    something happens to him at that moment of the shot."""
    stand(actor, person, until, looks_at=actor.take.doing[-1].get("looks_at"))


def watches_robot(actor, cue: dict, following: dict | None) -> None:
    """The cue "faces_robot": he stands as he stood, his eyes on the robot, until what follows."""
    stand(actor, cue["from"], until_what_follows(actor, cue, following), looks_at=actor.around.camera)


def turn_on_robot(actor, person: dict, until: float) -> None:
    """Sees the robot's arm coming and squares up to it where he stands, by the moment it reaches
    him: a step back from it, if he is nearer to it than he keeps."""
    hips, robot = actor.take.poses[-1].hips_position, actor.around.of_robot(until, (0.0, 0.0, 0.0))
    to_robot = Vector((robot.x - hips.x, robot.y - hips.y, 0.0))
    stands_over = robot - to_robot.normalized() * max(to_robot.length, KEEPS_OFF_THE_ROBOT)
    facing_it = {**person, "yaw_degrees": degrees(atan2(to_robot.y, to_robot.x))}
    stand(actor, facing_it, until, looks_at=actor.around.camera, hips=stands_over)


def until_what_follows(actor, cue: dict, following: dict | None) -> float:
    """The moment up to which a cue that leaves him standing has him stand: its end, or the end
    of the shot if nothing follows it."""
    return cue["end"] if following else actor.around.seconds
