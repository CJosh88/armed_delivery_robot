"""
The attacker while the robot's gripper holds his right forearm: caught,
pulling against it, wrenching free into a swing, giving up, standing subdued.

His body is the library's recordings of someone held by the right forearm: the
catch (caught), then two takes of the struggle that follows (struggle_on,
struggle_again) in turn, each at its own pace and from its start to its end,
for as long as he is held: no pull comes round again for three seconds. Each
is placed so that its held hand is at the gripper, his body pulling away from
it.

The recorded man was held by someone who walked off with him, a step at a
time. The gripper stays where it is. So the ground each recording gives is
taken out of it and he is stood on feet that keep their place (planted_feet.py):
he sits back, leans and heaves as recorded, braced. The recorded hand is not
kept either: finishing.py bends the arm again on every frame to put the
forearm into the jaws where they then are (gripped_arm.py).

Once he gives up he stands as someone does who has stopped fighting (the
library's idle_stand), the arm still in the jaws, until they open.
"""

import math

from mathutils import Quaternion, Vector

from in_blender.acting import on_guard
from in_blender.acting.gripped_arm import RIGHT_ARM
from in_blender.acting.on_guard import feet_of, let_down
from in_blender.acting.planted_feet import stood_on
from in_blender.acting.robot_fight import heading_of
from in_blender.acting.take import Movement
from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose

CATCH, CAUGHT_AT = "caught", "gripped"      # the clip of the catch, and its mark at which the hand is taken
STRUGGLES = ("struggle_on", "struggle_again")
STANDS = "idle_stand"
# The frame of each clip whose hand is put at the gripper, and whose feet he stands on, when it is placed.
HELD_HAND_AT = {CATCH: 14, "struggle_on": 25, "struggle_again": 16}
# Frames of the fades into the catch, from one take of the struggle to the next, out of it into a swing, and into standing still.
PULLS_BACK_OVER, PULLS_JOIN_OVER, WRENCHES_OVER, GIVES_UP_OVER = 8, 10, 8, 14
STANDS_BEHIND_GRIPPER = 0.45    # metres from the gripper to his hips once he has given up
# He pulls not straight back along the robot's arm but this far round to the robot's left, which
# keeps him in front of its camera and near where he swings from when he tears loose.
PULLS_ASIDE_DEGREES = 24.0
LOOKS_DOWN_AT = (0.6, 0.0, 0.3)             # in the robot's frame: the floor between them
KEEPS_HIS_FEET_WITHIN = 0.25                # metres from where the next recording would have them braced
YANKED_ROUND_A_FRAME = 10.0                 # degrees a frame, at most, that the hold turns him to itself


class Held:
    def __init__(self, actor, fight):
        self.actor, self.fight = actor, fight
        self.clip = None                # the recording he is held in now
        self.frame = 0.0                # the frame of it he has got to
        self.pulls = 0                  # how many takes of the struggle he has been through
        self.caught_at = 0.0            # the moment the jaws closed on him
        self.feet = None                # where his feet are braced
        self.standing = None            # once he has given up: his standing, as a movement

    def pulls_towards(self, seconds: float) -> float:
        """The direction, in radians, from where he stands to the gripper that holds him."""
        grab, robot = self.actor.around.grab_point(seconds), self.actor.around.of_robot(seconds, (0.0, 0.0, 0.0))
        return heading_of(robot - grab) + math.radians(PULLS_ASIDE_DEGREES)

    def is_caught(self, cue: dict, following: dict | None) -> None:
        """The jaws close on his forearm at the cue's mark: from then on he is the recorded catch."""
        on_guard.wait(self.actor, cue["from"], cue["mark"])
        self.clip, self.pulls, self.caught_at, self.feet, self.standing = None, 0, cue["mark"], None, None
        self.struggle(cue["end"])

    def struggles(self, cue: dict, following: dict | None) -> None:
        """Goes on pulling: to the end of the shot, if the session ends with him held."""
        self.struggle(on_guard.until_what_follows(self.actor, cue, following))

    def struggle(self, until: float) -> None:
        """Goes on being held up to that moment: with the recording he is in from where it has got
        to, and with the next one when it is at its end."""
        take, fps = self.actor.take, self.actor.fps
        while take.seconds < until - 0.5 / fps:
            fade = self.next_clip() if self.clip is None or self.frame > self.clip.last - 0.5 else 0
            began, runs_out = take.seconds, take.seconds + (self.clip.last - self.frame) / fps
            pulling = self.braced(self.clip, began, self.frame)
            fade = max(fade, self.frames_to_turn_to(pulling(began))) if fade else 0
            take.play(pulling, min(until, runs_out), fade, both_hands=False, looks_at=self.actor.around.camera)
            self.frame += (take.seconds - began) * fps

    def frames_to_turn_to(self, pose: Pose) -> int:
        """The frames he needs at least to come round to a pose from how he is: caught facing
        another way, he is pulled round, not spun."""
        skeleton = self.actor.skeleton
        turns = skeleton.heading(pose) - skeleton.heading(self.actor.take.poses[-1])
        return round(abs(math.degrees((turns + math.pi) % (2 * math.pi) - math.pi)) / YANKED_ROUND_A_FRAME)

    def next_clip(self) -> int:
        """Takes up the next recording, and returns the frames of the fade into it: the catch first,
        from the moment its hand is taken, then the takes of the struggle in turn."""
        library = self.actor.library
        if self.clip is None:
            self.clip, self.frame = library[CATCH], float(library[CATCH].marks[CAUGHT_AT])
            return PULLS_BACK_OVER
        self.clip, self.frame = library[STRUGGLES[self.pulls % len(STRUGGLES)]], 0.0
        self.pulls += 1
        return PULLS_JOIN_OVER

    def braced(self, clip: Clip, began: float, first_frame: float) -> Movement:
        """A recording of being held, at its own pace from a frame of it, as someone is whom a fixed
        thing holds: the held hand of one frame at the gripper, the ground the recording gives
        taken out, the feet where that frame has them: or where they are braced already, if that is near."""
        skeleton, fps = self.actor.skeleton, self.actor.fps
        keeps_place = lambda frame: in_place(clip, min(frame, clip.last))
        held_as = keeps_place(HELD_HAND_AT[clip.name])
        hand = skeleton.positions(skeleton.orientations(held_as), held_as.hips_position)[RIGHT_ARM.hand]
        turn = Quaternion(UP, self.pulls_towards(self.caught_at))
        origin = self.actor.around.grab_point(self.caught_at) - turn @ Vector((hand.x, hand.y, 0.0))
        placement = Placement(turn, Vector((origin.x, origin.y, 0.0)))
        feet = let_down(skeleton, feet_of(skeleton, placement.of(held_as)))
        if self.feet and all((feet[leg].ankle - self.feet[leg].ankle).length < KEEPS_HIS_FEET_WITHIN for leg in feet):
            feet = self.feet
        self.feet = feet
        return lambda seconds: stood_on(skeleton, placement.of(keeps_place(first_frame + (seconds - began) * fps)), feet)

    def breaks_free(self, cue: dict, following: dict | None) -> None:
        """Wrenches the arm out of the jaws as the cue starts, straight into a swing that lands on the robot at its mark."""
        self.fight.swing(cue["mark"], self.fight.placement(cue["mark"]), cue["start"], fade=WRENCHES_OVER)
        self.fight.spring_back(cue)

    def gives_up(self, cue: dict, following: dict | None) -> None:
        """Stops pulling and stands, out of breath, head down, the arm still in the jaws."""
        around, fps = self.actor.around, self.actor.fps
        clip, gave_up = self.actor.library[STANDS], cue["start"]
        towards = self.pulls_towards(gave_up)
        spot = around.grab_point(gave_up) - Vector((math.cos(towards), math.sin(towards), 0.0)) * STANDS_BEHIND_GRIPPER
        stands = Placement.at((spot.x, spot.y), math.degrees(towards))
        self.standing = lambda seconds: stands.of(clip.pose_at((seconds - gave_up) * fps))
        self.stand(cue["end"], GIVES_UP_OVER)

    def stands_subdued(self, cue: dict, following: dict | None) -> None:
        """Goes on standing as he stood when he gave up."""
        if self.standing is None:
            self.gives_up(cue, following)
        self.stand(cue["end"], 0)

    def stand(self, until: float, fade: int) -> None:
        """Stands up to that moment, and on until the gripper opens if it holds him then."""
        around = self.actor.around
        at_the_floor = lambda seconds: around.of_robot(seconds, LOOKS_DOWN_AT)
        self.actor.take.play(self.standing, around.held_until(until) or until, fade, both_hands=False, looks_at=at_the_floor)


def in_place(clip: Clip, frame: float) -> Pose:
    """The clip's pose at a frame, with the ground the clip covers from its start to its end taken
    out evenly: what is left is how the body moves about one spot."""
    pose = clip.pose_at(frame)
    return Pose(pose.rotations, pose.hips_position - clip.ends_at * (frame / clip.last), pose.hips_orientation)
