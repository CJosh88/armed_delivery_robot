"""
The arm's pose at every frame of a shot: where its motors are told to be
(arm_acts.py, arm_track.py) plus what its springs add to that (arm_springs.py),
worked out in steps much shorter than a frame. Plain arithmetic, no Blender.

Everything is fixed by the shot alone, so it looks the same every time it is rendered.
"""

import math

from in_blender.robot_body.arm_acts import Script
from in_blender.robot_body.arm_pose import Pose
from in_blender.robot_body.arm_springs import Springs

STEPS_PER_FRAME = 10
# Someone held by the gripper pulls against it in jerks. How far a hard jerk bends each joint, in degrees;
# how often they come; and how quickly one sets in and then eases off, in seconds.
TUG = Pose(yaw=3.2, shoulder=1.8, elbow=3.8, wrist=4.4, jaws=0.0)
TUG_EVERY, TUG_SETS_IN, TUG_EASES_OFF = 0.52, 0.07, 0.16
JAWS_NEVER_BELOW = 0.001


def poses_of(script: Script, fps: int, frames: int) -> list[Pose]:
    """One pose per frame; the first frame is the shot's first moment."""
    step = 1.0 / (fps * STEPS_PER_FRAME)
    springs, poses = Springs(), []
    before = now = script.track.at(0.0)
    for number in range(frames * STEPS_PER_FRAME):
        seconds = number * step
        if number % STEPS_PER_FRAME == 0:
            poses.append(sprung(now, springs))
        after = script.track.at(seconds + step)
        for at, speeds in script.knocks:
            if seconds <= at < seconds + step:
                springs.knock(speeds)
        motor_acceleration = [(a - 2 * b + c) / step ** 2 for a, b, c in zip(after, now, before)]
        # A motor that stops because the arm has hit something does not leave the arm running on.
        if any(seconds - step <= at < seconds + step for at in script.stops):
            motor_acceleration = [0.0] * len(now)
        if any(seconds <= at < seconds + step for at in script.stops):
            motor_speed = [(b - c) / step for b, c in zip(now, before)]
            springs.stop_dead([motor + spring for motor, spring in zip(motor_speed, springs.speed)])
        springs.step(motor_acceleration, pull(script.holds, seconds), step)
        before, now = now, after
    return poses


def sprung(motors: Pose, springs: Springs) -> Pose:
    pose = Pose(*(told + offset for told, offset in zip(motors, springs.offset)))
    return pose._replace(jaws=max(pose.jaws, JAWS_NEVER_BELOW))


def pull(holds: list[tuple], seconds: float) -> list[float]:
    """How far the pulling of someone the gripper holds would bend each joint at this moment.
    They pull in jerks, at uneven intervals, each of its own strength and in its own direction."""
    held_for = next((seconds - since for since, until in holds if since <= seconds < until), None)
    bend = [0.0] * len(TUG)
    if held_for is None:
        return bend
    latest = int(held_for / TUG_EVERY)
    for number in (latest - 1, latest, latest + 1):         # an earlier jerk is still easing off, the next may be early
        since = held_for - TUG_EVERY * (number + 0.3 * math.sin(12.9 * number))
        if number < 0 or since < 0:
            continue
        strength = (0.45 + 0.55 * abs(math.sin(7.1 * number + 1.0))) * jerk(since)
        for joint, most in enumerate(TUG):
            bend[joint] += most * strength * math.sin(number * (1.7 + 0.9 * joint) + 2.0 * joint)
    return bend


def jerk(seconds: float) -> float:
    """The course of one jerk from its start: quickly up to 1, then dying away."""
    if seconds < TUG_SETS_IN:
        return seconds / TUG_SETS_IN
    return math.exp(-(seconds - TUG_SETS_IN) / TUG_EASES_OFF)
