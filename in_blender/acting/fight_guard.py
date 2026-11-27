"""
The attacker on guard against the robot: the stance he stands in whenever he
is not swinging at it, and where he stands in it.

The stance is the library's "bat_ready", the one he beats the worker from
(stance.py): feet wide apart, the left one ahead, knees bent, the bat cocked at
the right shoulder in both hands, rocking in and out. He faces the robot in it
as the clip faces the one it threatens. A right-handed swing begins from a
left foot towards its target, so the level swings begin from these feet
(level_swing.py); his chest stays within half a right angle of the robot. He
stands in the middle of the cell the session has him in, whichever way the
robot faces, and takes another place only when the session moves him or the
robot is somewhere else than before: then he turns and steps (coming_over.py).

The recorded man spends the first two thirds of a second setting his feet.
What comes after is a round: a second and a half that he goes through again
and again, a little slower than it was recorded, each round going over into
the next during a few frames, so he is never still. His feet were recorded a
little above the floor, each by its own amount, and each is put down by that
much.
"""

from math import radians

from mathutils import Quaternion, Vector

from in_blender.acting.coming_over import coming_over
from in_blender.acting.out_of_stance import feet_of, standing_on
from in_blender.acting.take import Movement
from in_blender.motion import biped
from in_blender.motion.pose import UP, Placement, Pose

STANCE = "bat_ready"
ROUND_FROM = 16                 # the frame of the recording a round begins at: from here on the feet are set
PACE = 0.9                      # of the recorded pace: a man who waits, not one who is about to strike
ROUNDS_JOIN_OVER = 8            # frames in which the end of one round goes over into the start of the next
TURNS_OVER = 12                 # frames in which he comes into the stance from something else, with steps
SAME_PLACE_WITHIN = 0.01        # metres, and radians: a place this near to the one he has is the one he has


class Guard:
    def __init__(self, fight):
        self.fight, self.actor = fight, fight.actor
        actor = self.actor
        self.clip = actor.library[STANCE]
        self.lasts = (self.clip.last - ROUND_FROM) / (actor.fps * PACE)     # seconds a round takes
        hips = sum((pose.hips_position for pose in self.clip.poses[ROUND_FROM:]), Vector()) / (self.clip.last - ROUND_FROM + 1)
        self.middle = Vector((hips.x, hips.y, 0.0))     # where the recorded hips are on average, in the clip's own space
        self.floats = self.feet_above_floor()
        self.home = None                # where the stance is placed
        self.began = 0.0                # the moment of the shot at which the round now playing began
        self.round = None               # that round as a movement, with his coming over into it
        self.stood_at = -1              # how many poses the take had when he last stood in the stance

    def feet_above_floor(self) -> dict[biped.Leg, Vector]:
        """How far above the floor each foot of the recording is at its lowest."""
        skeleton = self.actor.skeleton
        ankles = [feet_of(skeleton, pose) for pose in self.clip.poses[ROUND_FROM:]]
        return {leg: Vector((0.0, 0.0, min(feet[leg][0].z for feet in ankles) - skeleton.head[leg.foot].z)) for leg in biped.LEGS}

    def stands_at(self, person: dict) -> None:
        """Takes his place for a person of a scene state: in that cell, the stance facing where they face."""
        turn = Quaternion(UP, radians(person["yaw_degrees"]))
        home = Placement(turn, Vector((*person["position"], 0.0)) - turn @ self.middle)
        moved = self.home is None or (home.move - self.home.move).length > SAME_PLACE_WITHIN \
            or home.turn.rotation_difference(self.home.turn).angle > SAME_PLACE_WITHIN
        if moved:
            self.home, self.stood_at = home, -1

    @property
    def spot(self) -> Vector:
        """The point of the floor his hips are over, more or less, while he stands."""
        return self.home.turn @ self.middle + self.home.move

    def is_standing(self) -> bool:
        """Whether the take's last pose is of the stance, where it is placed now."""
        return self.stood_at == len(self.actor.take.poses)

    def round_from(self, began: float) -> Movement:
        """One round of the stance as a movement of the shot, begun at that moment."""
        home, clip, fps = self.home, self.clip, self.actor.fps
        return lambda seconds: self.on_the_floor(home.of(clip.pose_at(ROUND_FROM + (seconds - began) * fps * PACE)))

    def on_the_floor(self, pose: Pose) -> Pose:
        skeleton = self.actor.skeleton
        feet = {leg: (ankle - self.floats[leg], foot, toes) for leg, (ankle, foot, toes) in feet_of(skeleton, pose).items()}
        return standing_on(skeleton, pose, feet)

    def carried_on(self, seconds: float) -> Pose:
        """The stance at a moment, had he gone on standing in it: what a blow struck out of it stands on."""
        return self.round(seconds)

    def stand(self, until: float, comes_over: int = TURNS_OVER) -> None:
        """Carries the take on in the stance up to that moment, round after round. If the take
        is doing something else he comes over into the stance during so many frames."""
        take, fps = self.actor.take, self.actor.fps
        while round(until * fps) >= len(take.poses):
            if not self.is_standing():
                self.begin_round(comes_over)
            elif take.seconds >= self.began + self.lasts:
                self.begin_round(ROUNDS_JOIN_OVER)
            ends = max(min(until, self.began + self.lasts), take.seconds + 1 / fps)
            self.fight.play(self.round, ends)
            self.stood_at = len(take.poses)

    def begin_round(self, comes_over: int = ROUNDS_JOIN_OVER) -> None:
        """Starts the stance's round afresh from where the take is, coming over into it during so many frames."""
        take = self.actor.take
        self.began = take.seconds
        self.round = coming_over(take, self.round_from(self.began), comes_over)
        self.stood_at = len(take.poses)

    def lay_over(self, overlay) -> None:
        """Lays something over the round now playing, given as what it makes of a movement:
        what a push or a flinch does to him while he stands."""
        self.round = overlay(self.round)
