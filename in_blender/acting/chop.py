"""
The blow down on the robot's head: the trunk and arms of the library's "chop"
(someone splitting wood, at the pace it was done at), struck out of the stance
he guards in. The clip begins with the hands over the head already, so the bat
goes straight up there from his shoulder; the recorded man took his axe up
past his face with his arms folded. The bat points on as it did at his
shoulder until it starts down, and his fists stay above his head: the recorded
hands held an axe beside the head, and his own would lay the bat flat across
the top of his. He stands as he stood when the blow began:
the same feet, the hips turned until the bat comes down over the robot, drawn
back a little as the bat goes up and brought a hand's breadth towards the
robot as it falls, so that his weight goes in behind the blow (out_of_stance.py).

The bat is stopped at the frame in which it first touches the robot, and that
frame is put on the moment the blow is to land. A blow that misses comes down
beside the robot, as far as the recording takes it. He straightens up out of
it before he turns back to the robot, so that the bat comes up where it went
down and not across the robot's head.
"""

from math import asin, atan2

from mathutils import Quaternion, Vector

from in_blender.acting import robot_target
from in_blender.acting.bat_in_hand import point_on_bat, touches
from in_blender.acting.bat_lands import first_touch
from in_blender.acting.out_of_stance import on_the_legs_of, sprung_back, with_upper_body
from in_blender.motion import limb_fit
from in_blender.motion.pose import UP, Pose, eased

CHOP = "chop"
LANDS_BEFORE_LOWEST = 1.5               # frames before the bat is at its lowest: about where it meets the robot's head
AIMS_WITH = 0.5                         # metres beyond the fist: the place on the bat that is brought over the robot
BARREL_FROM = 0.25                      # metres beyond the fist from which the bat counts as hitting the robot
DRAWS_BACK = 0.04                       # metres his hips go back from the robot as the bat goes up
GOES_IN, GOES_DOWN = 0.08, 0.03         # metres they are towards the robot, and lower, when it has come down
MISSES_BY = 0.32                        # metres beside the middle of the robot that a blow that misses comes down
LOOKED_AT_EVERY = 0.05                  # frames between two looks at where the bat is
FASTEST = 1.2                           # times the recorded pace, when there is less time than the blow takes
JOINS_OVER = 7                          # frames in which trunk and arms go over from the stance's to the blow's
# Up to this frame of the clip the bat points as it did at his shoulder, and so many frames later
# as the recording has it; meanwhile his fists keep this far from the middle of his head (metres).
STAYS_COCKED_UNTIL, COMES_OVER_IN = 9.5, 1.5
FISTS_CLEAR_HEAD_BY = 0.25
SPRINGS_FROM = 1.0                      # frames before it landed: the pose the bat springs back towards
STAYS_DOWN = 3                          # frames a blow that has missed stays at its lowest
RECOVERS_OVER = 13                      # frames in which he is back in the stance
TURNS_BACK_OVER = 5                     # frames in which, straightened up after a miss, he turns back to the robot


class Chop:
    def __init__(self, fight):
        self.fight, self.actor = fight, fight.actor
        self.clip = self.actor.library[CHOP]
        self.raised, self.lowest = self.clip.marks["raised"], self.clip.marks["lands"]
        self.stands = None              # the stance as he stood when the blow now struck began
        self.cocked = Vector()          # the way the bat pointed out of his fist then
        self.towards = Vector()         # the way to the robot from there, level

    def hit(self, lands: float, not_before: float, until: float) -> None:
        """Lands on the robot's head at that moment and springs back off it."""
        self.begin(lands, not_before)
        aim = self.aim(robot_target.top_of_head(self.actor.around, lands))
        touch = self.touch(lands, aim)
        self.blow(lands, touch, aim)
        rebound = sprung_back(self.struck(touch, aim), self.struck(touch - SPRINGS_FROM, aim), lands)
        self.fight.play(rebound, lands + 1 / self.actor.fps)
        self.fight.guard.stand(until, RECOVERS_OVER)

    def miss(self, passes: float, not_before: float, until: float) -> None:
        """Comes down beside the robot, passing the height of its head at that moment, and he
        straightens up out of it."""
        fps = self.actor.fps
        self.begin(passes, not_before)
        head = robot_target.top_of_head(self.actor.around, passes)
        on_target = self.aim(head)
        level = self.touch(passes, on_target)
        beside = asin(min(1.0, MISSES_BY / (head - self.stands.hips_position).length))
        aim = on_target + (beside if on_target > 0.0 else -beside)
        self.blow(passes, level, aim)
        down = passes + (self.lowest - level) / fps
        self.fight.play(lambda seconds: self.struck(level + (seconds - passes) * fps, aim), down + STAYS_DOWN / fps)
        self.straighten_up(aim, until - TURNS_BACK_OVER / fps)
        self.fight.guard.stand(until, TURNS_BACK_OVER)

    def straighten_up(self, aim: float, by: float) -> None:
        """From the blow at its lowest: trunk and arms go back to how the stance has them and the
        hips back over the feet by that moment, still turned the way he struck."""
        begins = self.actor.take.seconds
        low = self.struck(self.lowest + STAYS_DOWN, aim)

        def rising(seconds: float) -> Pose:
            up = eased(min(1.0, max(0.0, (seconds - begins) / max(by - begins, 1e-6))))
            return on_the_legs_of(self.actor.skeleton, self.stands, with_upper_body(low, self.stands, up), aim,
                                  self.moved(self.lowest) * (1.0 - up))
        self.fight.play(rising, by)

    def begin(self, arrives: float, not_before: float) -> None:
        """Stands on guard until the blow has to begin for its bat to arrive at that moment, and
        takes the stance he then has as the one to strike out of."""
        take, fps = self.actor.take, self.actor.fps
        begins = arrives - (self.lowest - LANDS_BEFORE_LOWEST) / fps
        self.fight.stand(max(not_before, begins, take.seconds + 1 / fps))
        self.stands = self.fight.guard.carried_on(take.seconds)
        skeleton = self.actor.skeleton
        orientation = skeleton.orientations(self.stands)
        _, self.cocked = self.fight.grip.fist("R", orientation, skeleton.positions(orientation, self.stands.hips_position))

    def aim(self, target: Vector) -> float:
        """How far the hips have to be turned, in radians to the left, for the bat to come down over a point."""
        towards = target - self.stands.hips_position
        self.towards = Vector((towards.x, towards.y, 0.0)).normalized()
        untouched = self.struck(self.lowest, 0.0)
        bat = point_on_bat(self.actor.skeleton, untouched, AIMS_WITH) - untouched.hips_position
        return atan2(towards.y, towards.x) - atan2(bat.y, bat.x)

    def touch(self, seconds: float, aim: float) -> float:
        """The frame of the blow at which the bat, coming down, first touches the robot as it stands at that moment."""
        robot = robot_target.body(self.actor.around, seconds)
        on_robot = lambda frame: touches(self.actor.skeleton, self.struck(frame, aim), robot, BARREL_FROM)
        looks = round((self.lowest - self.raised) / LOOKED_AT_EVERY) + 1
        frames = [self.raised + step * LOOKED_AT_EVERY for step in range(looks)]
        first = next((frame for frame in frames if on_robot(frame)), None)
        if first is None:
            return float(self.lowest)
        return first if first == frames[0] else first_touch(on_robot, first - LOOKED_AT_EVERY, first)

    def blow(self, arrives: float, touch: float, aim: float) -> None:
        """Takes the bat up and brings it down so that the frame `touch` falls on that moment."""
        take, fps = self.actor.take, self.actor.fps
        begins = take.seconds
        # With less time than the blow takes it is played a little faster, and then begun part of the way in.
        first = max(0.0, touch - (arrives - begins) * fps * FASTEST)
        frame_at = lambda seconds: first + (touch - first) * (seconds - begins) / (arrives - begins)
        joined = lambda seconds: eased(min(1.0, (seconds - begins) * fps / JOINS_OVER))
        striking = lambda seconds: self.struck(frame_at(seconds), aim, joined(seconds))
        self.fight.play(striking, arrives, FISTS_CLEAR_HEAD_BY)

    def struck(self, frame: float, aim: float, joined: float = 1.0) -> Pose:
        """His pose for a frame of the blow: the stance with trunk and arms so far gone over to the
        blow's, the hips turned so far to aim it and moved as the bat's weight moves him."""
        strikes = with_upper_body(self.stands, self.clip.pose_at(frame), joined)
        struck = on_the_legs_of(self.actor.skeleton, self.stands, strikes, aim * joined, self.moved(frame) * joined)
        return self.with_bat_cocked(struck, frame, aim * joined)

    def with_bat_cocked(self, pose: Pose, frame: float, turned: float) -> Pose:
        """The pose with the bat pointing out of his right fist as it did in the stance, turned as
        far as his hips are, for as long as a frame of the blow has it stay so."""
        stays = 1.0 - eased(min(1.0, max(0.0, (frame - STAYS_COCKED_UNTIL) / COMES_OVER_IN)))
        if stays == 0.0:
            return pose
        skeleton, grip = self.actor.skeleton, self.fight.grip
        orientation = skeleton.orientations(pose)
        position = skeleton.positions(orientation, pose.hips_position)
        fist, _ = grip.fist("R", orientation, position)
        grip.put("R", orientation, position, fist, Quaternion(UP, turned) @ self.cocked, stays)
        arm = grip.arms["R"]
        limb_fit.roll_forearm_with_hand(skeleton, orientation, position, arm)
        bent_again = (arm.upper, arm.forearm, arm.twist, arm.hand)
        return pose.with_rotations({bone: skeleton.rotation_of(bone, orientation) for bone in bent_again})

    def moved(self, frame: float) -> Vector:
        """Where the hips are for a frame of the blow, from where they are in the stance."""
        drawn_back = eased(min(1.0, frame / self.raised))
        fallen = eased(min(1.0, max(0.0, (frame - self.raised) / (self.lowest - self.raised))))
        along = -DRAWS_BACK * drawn_back + (DRAWS_BACK + GOES_IN) * fallen
        return self.towards * along - Vector((0.0, 0.0, GOES_DOWN * fallen))
