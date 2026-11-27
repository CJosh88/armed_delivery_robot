"""
What the arm does beyond what its motors are told. A joint is not rigid: the
arm hangs on its motor as on a stiff spring with a damper. So when a motor sets
off, the arm lags a little; when the motor stops, the arm runs on and swings
back; and when the arm is struck or pulled, it gives and recovers.

Plain arithmetic, no Blender. Each joint keeps two numbers: how far the arm is
from where its motor holds it, and how fast that is changing.
"""

import math

from in_blender.robot_body.arm_pose import Pose

# How fast each joint swings on its spring, in swings a second, and how quickly the swinging
# dies (1 would be no swinging at all). The jaws are geared down so far that they do not swing.
HERTZ = Pose(yaw=3.4, shoulder=4.0, elbow=5.0, wrist=7.0, jaws=14.0)
DAMPING = Pose(yaw=0.42, shoulder=0.42, elbow=0.42, wrist=0.5, jaws=1.0)
REBOUND = 0.12              # the share of its speed with which the arm comes back off what stops it dead


class Springs:
    def __init__(self):
        self.offset = [0.0] * len(Pose._fields)
        self.speed = [0.0] * len(Pose._fields)

    def step(self, motor_acceleration: list[float], load: list[float], seconds: float) -> None:
        """Moves on by a short time. The motors' own acceleration is what makes the arm lag and
        run on; load is how far a steady pull from outside would bend each joint."""
        for joint, (hertz, damping) in enumerate(zip(HERTZ, DAMPING)):
            stiffness = (2 * math.pi * hertz) ** 2
            pull = -stiffness * (self.offset[joint] - load[joint]) - 2 * damping * math.sqrt(stiffness) * self.speed[joint]
            self.speed[joint] += (pull - motor_acceleration[joint]) * seconds
            self.offset[joint] += self.speed[joint] * seconds

    def knock(self, speeds: Pose) -> None:
        """A blow: each joint is given that much speed at once."""
        self.speed = [speed + knock for speed, knock in zip(self.speed, speeds)]

    def stop_dead(self, arm_speed: list[float]) -> None:
        """The arm has run into something that does not give: instead of running on, it comes
        back off it a little. arm_speed is how fast each joint was turning as it hit."""
        self.speed = [-REBOUND * speed for speed in arm_speed]
