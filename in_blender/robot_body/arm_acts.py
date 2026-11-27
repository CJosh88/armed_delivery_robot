"""
What the arm does in each clip of a shot's "arm" track (src/director.py): the
moves of its motors, and the blows and pulls it takes from outside. Plain
arithmetic, no Blender.

Every clip starts from wherever the arm is and, except for a grip that holds,
ends folded away. The motors are told to arrive a little before the clip's
mark, so that the arm has stopped swinging on its springs when the mark comes.
"""

import math

from in_blender.robot_body.arm_pose import REST, Pose, reaching
from in_blender.robot_body.arm_track import ELBOW_FIRST, SHOULDER_FIRST, Move, Track, driven, into_contact
from in_blender.robot_body.measures import JAWS_ON_AN_ARM, JAWS_OPEN, JAWS_SHUT, MOUNT_SIDE
from in_blender.robot_motion import DrivePath

# Where the hold point goes, in the robot's frame (measures.py), and how many degrees above
# the horizontal the hand then points.
GRAB_POINT, GRAB_PITCH = (0.65, 0.08 * MOUNT_SIDE, 1.15), 50.0            # the attacker's forearm
REACH_POINT, REACH_PITCH = (0.80, 0.10 * MOUNT_SIDE, 0.70), -15.0         # towards someone sitting on the floor
PUSH_FROM_POINT, PUSH_FROM_PITCH = (0.44, 0.09 * MOUNT_SIDE, 1.10), 55.0  # drawn back before a push
PUSH_POINT, PUSH_PITCH = (0.83, 0.03 * MOUNT_SIDE, 1.22), 32.0            # fingertips on the attacker's chest
BLOCK_PITCH = 0.0
# With the person on the floor straight behind the attacker the arm cannot be put between
# them, so it reaches past the attacker's side instead (metres ahead, metres to the left).
PAST_THE_ATTACKER = (1.05, 0.42 * MOUNT_SIDE)
# How much further than the chest a push goes when the attacker gives way, in metres.
FOLLOW_THROUGH = {"push_resisted": 0.0, "push_staggers": 0.10, "push_back": 0.16, "push_down": 0.20}
FOLLOW_SECONDS = 0.16
WIND_UP_SHARE = 0.58        # of the time before a push lands, spent drawing the arm back

SETTLING = 0.09             # seconds before a mark at which the motors have arrived
# Folding away, the arm drops out of the camera's sight well before it is fully folded. So it
# is given until a little after the end of its clip, which lets it fold at a speed a motor has.
FOLDED_AFTER = 0.15         # seconds after the end of a clip
QUICKEST_WITHDRAWAL = 0.40  # the least time a fold takes, even when a clip leaves it less
WITHDRAWAL = 0.42           # seconds before the end of a clip at which an arm held out starts to fold
JAWS_HALF_OPEN = 0.08
JAWS_SNAP, JAWS_RELEASE = 0.06, 0.12            # seconds the jaws take to shut, and to open
TOUCH, HESITATION, PRESS = 0.10, 0.14, 0.08     # seconds the arm stays after reaching, after a failed grab, on a chest

# A shove sweeps the arm aside (degrees, towards the side it is already on) and makes it give.
SHOVE = Pose(yaw=24.0, shoulder=-7.0, elbow=14.0, wrist=6.0, jaws=0.0)
SHOVE_SECONDS = 0.16
RECOVERS = 0.35             # the share of the sweep the arm then makes good, if it has the time
# The bat drives the arm down: the speed it gives each joint (degrees a second), and how
# far the motors then give under it, over how many seconds.
BAT_KNOCK = Pose(yaw=-40.0 * MOUNT_SIDE, shoulder=-340.0, elbow=-170.0, wrist=-260.0, jaws=0.0)
BAT_SAG, BAT_SAG_SECONDS = Pose(yaw=0.0, shoulder=-7.0, elbow=-4.0, wrist=-6.0, jaws=0.0), 0.2
# Torn out of the gripper, the attacker's arm drags the robot's with it, to its outer side.
WRENCH = Pose(yaw=15.0 * MOUNT_SIDE, shoulder=5.0, elbow=-16.0, wrist=12.0, jaws=0.0)
WRENCH_KNOCK = Pose(yaw=140.0 * MOUNT_SIDE, shoulder=0.0, elbow=0.0, wrist=260.0, jaws=0.0)
WRENCH_SECONDS = 0.18

HOLDING = reaching(GRAB_POINT, GRAB_PITCH, JAWS_ON_AN_ARM)


class Script:
    """All that happens to the arm in one shot."""

    def __init__(self, shot: dict):
        self.track = Track(standing_pose(shot["start"]))
        self.drive = DrivePath(shot["start"]["robot"], shot["robot"])
        self.knocks = []        # (seconds, the speed the blow gives each joint, as a Pose of degrees a second)
        self.stops = []         # the moments the arm runs into something that does not give
        self.holds = []         # (from, until): the stretches in which the gripper holds someone pulling against it


def standing_pose(state: dict) -> Pose:
    """The pose of the arm in a still (src/scene_state.py): folded away, or holding the attacker's arm."""
    return HOLDING if state["robot"]["gripping"] else REST


def script_of(shot: dict) -> Script:
    script = Script(shot)
    holding_since = None
    for clip in shot["arm"]:
        if holding_since is not None:
            # The grip lasts until the jaws are opened, or until whatever else the arm does next.
            script.holds.append((holding_since, clip["mark"] if clip["name"] == "lets_go" else clip["start"]))
        ACTS[clip["name"]](script, clip)
        holding_since = clip["mark"] if clip["name"] == "grab_holds" else None
    if holding_since is not None:
        script.holds.append((holding_since, shot["seconds"]))
    return script


def reach_out(script: Script, clip: dict, pose: Pose) -> None:
    script.track.add(Move(clip["start"], clip["mark"] - SETTLING, pose, SHOULDER_FIRST))


def withdraw(script: Script, start: float, clip: dict) -> None:
    """Folds the arm away, so that it is out of sight by the end of the clip if the clip leaves it the time."""
    script.track.add(Move(start, max(clip["end"] + FOLDED_AFTER, start + QUICKEST_WITHDRAWAL), REST, ELBOW_FIRST))


def move_jaws(script: Script, start: float, opening: float, takes: float) -> None:
    """The jaws alone go to an opening, while the rest of the arm stays as it is."""
    script.track.add(Move(start, start + takes, script.track.at(start)._replace(jaws=opening)))


def reaches(script: Script, clip: dict) -> None:
    reach_out(script, clip, reaching(REACH_POINT, REACH_PITCH, JAWS_HALF_OPEN))
    withdraw(script, clip["mark"] + TOUCH, clip)


def grab_misses(script: Script, clip: dict) -> None:
    """The jaws snap shut on nothing: they are half way shut at the mark."""
    reach_out(script, clip, reaching(GRAB_POINT, GRAB_PITCH, JAWS_OPEN))
    move_jaws(script, clip["mark"] - JAWS_SNAP / 2, JAWS_SHUT, JAWS_SNAP)
    withdraw(script, clip["mark"] + HESITATION, clip)


def grab_holds(script: Script, clip: dict) -> None:
    """Ends closed on the attacker's arm and stays there: a later clip lets go or is torn loose."""
    reach_out(script, clip, reaching(GRAB_POINT, GRAB_PITCH, JAWS_OPEN))
    move_jaws(script, clip["mark"] - JAWS_SNAP / 2, JAWS_ON_AN_ARM, JAWS_SNAP)


def lets_go(script: Script, clip: dict) -> None:
    move_jaws(script, clip["mark"], JAWS_OPEN, JAWS_RELEASE)
    withdraw(script, clip["mark"] + JAWS_RELEASE, clip)


def is_torn_loose(script: Script, clip: dict) -> None:
    torn = add(script.track.at(clip["mark"]), WRENCH)._replace(jaws=JAWS_OPEN)
    script.track.add(Move(clip["mark"], clip["mark"] + WRENCH_SECONDS, torn, pace=driven))
    script.knocks.append((clip["mark"], WRENCH_KNOCK))
    withdraw(script, clip["mark"] + WRENCH_SECONDS, clip)


def pushes(script: Script, clip: dict) -> None:
    """Draws back, then thrusts at the attacker's chest. If the attacker holds their ground the
    arm stops dead on them; if they give way it follows them through."""
    drawn_back = clip["start"] + WIND_UP_SHARE * (clip["mark"] - clip["start"])
    script.track.add(Move(clip["start"], drawn_back, reaching(PUSH_FROM_POINT, PUSH_FROM_PITCH, JAWS_SHUT), SHOULDER_FIRST))
    script.track.add(Move(drawn_back, clip["mark"], reaching(PUSH_POINT, PUSH_PITCH, JAWS_SHUT), pace=into_contact))
    further = FOLLOW_THROUGH[clip["name"]]
    if further:
        beyond = (PUSH_POINT[0] + further, PUSH_POINT[1], PUSH_POINT[2])
        script.track.add(Move(clip["mark"], clip["mark"] + FOLLOW_SECONDS, reaching(beyond, PUSH_PITCH, JAWS_SHUT), pace=driven))
        withdraw(script, clip["mark"] + FOLLOW_SECONDS, clip)
    else:
        script.track.stay(clip["mark"])
        script.stops.append(clip["mark"])
        withdraw(script, clip["mark"] + PRESS, clip)


def blocks(script: Script, clip: dict) -> None:
    """Holds the arm out between the two people until the attacker knocks it away, or until the clip is over."""
    held_out = reaching(block_point(script, clip), BLOCK_PITCH, JAWS_SHUT)
    reach_out(script, clip, held_out)
    leaves = clip["end"] - WITHDRAWAL
    if clip.get("knocked_by") == "shoves_arm_aside":
        leaves = shoved_aside(script, clip, held_out)
    elif clip.get("knocked_by") == "strikes_robot_arm":
        leaves = struck_by_bat(script, clip, held_out)
    withdraw(script, leaves, clip)


def block_point(script: Script, clip: dict) -> tuple[float, float, float]:
    """The clip's target, a point of the scene half way between the two people, in the robot's frame."""
    position, yaw_degrees, _ = script.drive.at(clip["start"])
    east, north, up = (clip["target"][0] - position[0], clip["target"][1] - position[1], clip["target"][2])
    yaw = math.radians(yaw_degrees)
    ahead = east * math.cos(yaw) + north * math.sin(yaw)
    left = north * math.cos(yaw) - east * math.sin(yaw)
    if abs(left) < 0.25:
        ahead, left = PAST_THE_ATTACKER
    return ahead, left, up


def shoved_aside(script: Script, clip: dict, held_out: Pose) -> float:
    """The arm is swept further to the side it is on, then makes a little of that good if it
    has the time. Returns the moment it starts to fold away."""
    side = math.copysign(1.0, held_out.yaw)
    swept = add(held_out, SHOVE._replace(yaw=SHOVE.yaw * side))
    pushed_until = clip["knocked_at"] + SHOVE_SECONDS
    script.track.add(Move(clip["knocked_at"], pushed_until, swept, pace=driven))
    leaves = max(pushed_until, clip["end"] - WITHDRAWAL)
    if leaves > pushed_until:
        recovered = Pose(*(there + RECOVERS * (here - there) for here, there in zip(held_out, swept)))
        script.track.add(Move(pushed_until, leaves, recovered))
    return leaves


def struck_by_bat(script: Script, clip: dict, held_out: Pose) -> float:
    """The blow drives the arm down on its springs and it rebounds, while its motors give a
    little. Returns the moment it starts to fold away."""
    script.knocks.append((clip["knocked_at"], BAT_KNOCK))
    given = clip["knocked_at"] + BAT_SAG_SECONDS
    script.track.add(Move(clip["knocked_at"], given, add(held_out, BAT_SAG)))
    return max(given, clip["end"] - WITHDRAWAL)


def add(pose: Pose, change: Pose) -> Pose:
    return Pose(*(value + more for value, more in zip(pose, change)))


ACTS = {"blocks": blocks, "reaches": reaches, "grab_misses": grab_misses, "grab_holds": grab_holds,
        "lets_go": lets_go, "is_torn_loose": is_torn_loose,
        "push_resisted": pushes, "push_back": pushes, "push_staggers": pushes, "push_down": pushes}
