"""
What the gun's mount does in each clip of a shot's "gun" track (src/director.py):
it lifts the gun into the camera's view and aims it, the gun fires and kicks,
and the mount puts it away again. Plain arithmetic, no Blender.

Outside its clips the gun is stowed, and a stowed gun is not there to be seen:
the pose of such a moment is None.
"""

import math

from in_blender.robot_body.gun_pose import STOWED, GunPose, aimed_at
from in_blender.robot_motion import DrivePath

SETTLING = 0.10             # seconds before the shot at which the gun is up and still
STAYS_UP = 0.30             # seconds after the shot before the mount starts to put the gun away
# The kick: the muzzle flips up and the gun runs back on its mount, most of it KICK_PEAKS_AFTER
# seconds after the shot, and both come back of themselves. It sets in slowly enough for the
# frame of the flash to show the gun still sharp, as the bullet has left before a gun has moved much.
KICK_PITCH, KICK_BACK, KICK_PEAKS_AFTER, KICK_SETS_IN = 11.0, 0.022, 0.08, 3.0
# The pistol's slide runs back and forward again as it reloads: how far, and from when to when after the shot.
SLIDE_TRAVEL, SLIDE_BACK = 0.045, (0.03, 0.075)


def aims_of(shot: dict) -> list[tuple[dict, GunPose]]:
    """Each clip of the "gun" track with the pose in which its shot is fired."""
    drive = DrivePath(shot["start"]["robot"], shot["robot"])
    return [(clip, aimed_at(in_robot_frame(clip["target"], drive, clip["mark"]))) for clip in shot["gun"]]


def pose_at(seconds: float, aims: list[tuple[dict, GunPose]]) -> GunPose | None:
    """The gun's pose at a moment of the shot, None while it is stowed."""
    for clip, aim in aims:
        if clip["start"] <= seconds < clip["end"]:
            return pose_in(clip, aim, seconds)
    return None


def pose_in(clip: dict, aim: GunPose, seconds: float) -> GunPose:
    if seconds < clip["mark"]:
        return between(STOWED, aim, (seconds - clip["start"]) / (clip["mark"] - SETTLING - clip["start"]))
    put_away_from = clip["mark"] + STAYS_UP
    return between(kicked(aim, seconds - clip["mark"]), STOWED, (seconds - put_away_from) / (clip["end"] - put_away_from))


def kicked(aim: GunPose, since_shot: float) -> GunPose:
    """The aimed gun that long after it fired."""
    beats = since_shot / KICK_PEAKS_AFTER
    kick = (beats * math.exp(1.0 - beats)) ** KICK_SETS_IN          # up to 1 at its peak, then dying away
    slide_is_back = SLIDE_BACK[0] <= since_shot < SLIDE_BACK[1]
    return aim._replace(pitch=aim.pitch + KICK_PITCH * kick, back=KICK_BACK * kick, slide=SLIDE_TRAVEL if slide_is_back else 0.0)


def between(first: GunPose, second: GunPose, share: float) -> GunPose:
    """Part of the way from one pose to another, as a motor goes: setting off and arriving gently."""
    share = min(1.0, max(0.0, share))
    done = 3 * share ** 2 - 2 * share ** 3
    return GunPose(*(here + (there - here) * done for here, there in zip(first, second)))


def in_robot_frame(target: list | None, drive: DrivePath, seconds: float) -> tuple | None:
    """A point of the scene as the robot has it at that moment: metres ahead, to its left and up."""
    if target is None:
        return None
    position, yaw_degrees, _ = drive.at(seconds)
    east, north, yaw = target[0] - position[0], target[1] - position[1], math.radians(yaw_degrees)
    return (east * math.cos(yaw) + north * math.sin(yaw), north * math.cos(yaw) - east * math.sin(yaw), target[2])
