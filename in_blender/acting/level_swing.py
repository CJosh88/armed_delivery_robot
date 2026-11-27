"""
The level swings at the robot: the library's "swing" and "swing_2", a batter's
two-handed swing with a stride and one without, each played whole.

A batter faces the plate, not the pitcher, and meets the ball where the bat is
square to the swing. So the robot is put where the ball would be: in front of
his chest as he stands, the swing itself heading past it to his left. Placed
so, the swing begins and ends in a stance close to the one he guards in
(fight_guard.py); the left foot's stride and half a step of the right are all
that the feet do, coming over into it and back (coming_over.py).

The bat is stopped at the frame in which it first touches the robot's mast,
and that frame is put on the moment the blow is to land. A swing that misses
is the same from a little further off: the bat passes in front of the robot
and the recording follows through for a few frames more.
"""

from math import atan2, radians

from mathutils import Quaternion, Vector

from in_blender.acting import robot_target
from in_blender.acting.bat_in_hand import BEYOND_THE_FIST, point_on_bat, touches
from in_blender.acting.bat_lands import first_touch
from in_blender.acting.coming_over import coming_over
from in_blender.acting.out_of_stance import sprung_back
from in_blender.acting.take import on_cue
from in_blender.motion.pose import UP, Placement

# For each swing: the frame at which the bat is square to it, where a batter meets the ball, and
# the degrees from the robot round to where the swing itself then has to head for the feet to
# come down where the stance has them.
WITH_A_STRIDE = ("swing", 12.5, 58.0)
WITHOUT_ONE = ("swing_2", 11.2, 65.0)
HITS_WITH = BEYOND_THE_FIST - 0.05      # metres beyond the fist: the place on the barrel that meets the robot
BARREL_FROM = 0.3               # metres beyond the fist from which the bat counts as hitting the robot
MISSES_BY = 0.22                # metres further from the robot than a swing that hits
LOOKS_BACK, LOOKED_AT_EVERY = 2.0, 0.05     # frames before it is square from which the touch is looked for, and how finely
FASTEST = 1.2                   # times the recorded pace, when there is less time than the swing takes
STEPS_IN_OVER = 7               # frames in which he comes over into the swing: the front foot leaves the floor in them
FOLLOWS_THROUGH = 3.0           # frames of the recording played on after a bat that has missed, before he catches himself
SPRINGS_FROM = 1.0              # frames before it landed: the pose the bat springs back towards
RECOVERS_OVER = 13              # frames in which he is back in the stance


class LevelSwing:
    def __init__(self, fight, swing: tuple[str, float, float] = WITH_A_STRIDE):
        self.fight, self.actor = fight, fight.actor
        name, self.square, self.heads_left_of_robot = swing
        self.clip = self.actor.library[name]
        self.struck = None              # the pose the last swing was stopped in on the robot, and the one it sprang back towards

    def placement(self, seconds: float, short_by: float = 0.0) -> Placement:
        """Where the swing is placed for its barrel, square to the swing, to be on the robot's mast
        at that moment; or so much short of it."""
        barrel = point_on_bat(self.actor.skeleton, self.clip.pose_at(self.square), HITS_WITH)
        target = robot_target.mast(self.actor.around, seconds, barrel.z)
        towards = level(target - self.fight.guard.spot).normalized()
        turn = Quaternion(UP, atan2(towards.y, towards.x) + radians(self.heads_left_of_robot))
        return Placement(turn, level(target - towards * short_by - turn @ barrel))

    def touch(self, placement: Placement, seconds: float) -> float:
        """The frame of the swing at which the bat first touches the robot as it stands at that
        moment; the frame it is square at if it touches nothing."""
        robot = robot_target.body(self.actor.around, seconds)
        on_robot = lambda frame: touches(self.actor.skeleton, placement.of(self.clip.pose_at(frame)), robot, BARREL_FROM)
        looks = round(LOOKS_BACK / LOOKED_AT_EVERY) + 1
        frames = [self.square - LOOKS_BACK + step * LOOKED_AT_EVERY for step in range(looks)]
        first = next((frame for frame in frames if on_robot(frame)), None)
        if first is None:
            return self.square
        return first if first == frames[0] else first_touch(on_robot, first - LOOKED_AT_EVERY, first)

    def swing(self, arrives: float, placement: Placement, not_before: float, fade: int = STEPS_IN_OVER) -> float:
        """Stands on guard until it is time, then swings so that the bat is on the robot, or
        passes it, at that moment. Returns the frame of the swing that moment has."""
        take, fps = self.actor.take, self.actor.fps
        touch = self.touch(placement, arrives)
        self.fight.stand(max(not_before, arrives - touch / fps))
        # With less time than the swing takes it is played a little faster, and then begun part of the way in.
        first = max(0.0, touch - (arrives - take.seconds) * fps * FASTEST)
        swinging = on_cue(self.clip, placement, [(take.seconds, first), (arrives, touch)])
        self.fight.play(coming_over(take, swinging, fade), arrives)
        self.struck = placement.of(self.clip.pose_at(touch)), placement.of(self.clip.pose_at(touch - SPRINGS_FROM))
        return touch

    def spring_back(self, lands: float, until: float) -> None:
        """The bat has landed on the robot: his arms are thrown back off it, and he comes back
        into the stance."""
        self.fight.play(sprung_back(*self.struck, lands), lands + 1 / self.actor.fps)
        self.fight.guard.stand(until, RECOVERS_OVER)

    def hit(self, lands: float, not_before: float, until: float) -> None:
        self.swing(lands, self.placement(lands), not_before)
        self.spring_back(lands, until)

    def miss(self, passes: float, not_before: float, until: float) -> None:
        """The same swing from too far off: the bat passes in front of the robot at that moment,
        the body carries round after it, and he catches himself back into the stance."""
        fps = self.actor.fps
        placement = self.placement(passes, short_by=MISSES_BY)
        square = self.swing(passes, placement, not_before)
        carried = passes + FOLLOWS_THROUGH / fps
        followed_through = passes + (self.clip.last - square) / fps
        through = on_cue(self.clip, placement, [(passes, square), (followed_through, self.clip.last)])
        self.fight.play(through, carried)
        self.fight.guard.stand(until, max(round((until - carried) * fps) - 1, 1))


def level(vector: Vector) -> Vector:
    return Vector((vector.x, vector.y, 0.0))
