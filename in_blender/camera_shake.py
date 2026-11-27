"""
The small movements of a camera bolted to a wheeled robot: a fine buzz while it
rolls and while it turns (a trace of it stays when it stands, from its motors
and fans), a lean into its turns, a nod as it pulls away and as it stops, and a
hard knock when the robot is struck. Plain arithmetic, no Blender.

Everything is a sum of sine waves fixed by the time alone, so a shot looks the
same every time it is rendered. The sizes are estimates judged by eye: nobody
measured a real robot.
"""

import math

# The buzz at full speed: degrees of roll, pitch and yaw, and metres up and down.
BUZZ_TURN = (0.15, 0.12, 0.05)
BUZZ_METRES = 0.0007
BUZZ_HERTZ = (4.3, 6.9, 9.3, 12.1, 15.2, 18.7)
FULL_SPEED, FULL_TURNING = 1.0, 60.0            # metres a second, degrees a second
# How much of the buzz there is when the robot stands, and when it turns on the spot at FULL_TURNING.
STANDING_SHARE, TURNING_SHARE = 0.06, 0.7
LEAN_PER_TURNING = 0.004                        # degrees of roll into a turn, for each degree a second
NOD_DEGREES, NOD_HERTZ, NOD_FADES_IN_SECONDS = 0.7, 3.0, 0.22
# A full-strength blow to the robot's body sets the whole robot swinging: degrees of roll, pitch
# and yaw, and metres sideways.
JOLT_TURN = (3.5, 2.0, 2.5)
JOLT_SIDEWAYS = 0.025
JOLT_HERTZ, JOLT_FADES_IN_SECONDS = 7.0, 0.16
# It also sets the camera rattling on its mount, far faster and soon over. The rattle is too fast for
# the shutter: it smears and bends the first frames after the blow, which is what makes a knock look hard.
RATTLE_TURN = (0.9, -0.7, 0.5)
RATTLE_HERTZ, RATTLE_FADES_IN_SECONDS = 23.0, 0.06


def ringing(seconds_since: float, hertz: float, fades_in: float) -> float:
    """A knock that swings back and forth and dies away, from the moment it happens."""
    if seconds_since < 0:
        return 0.0
    return math.exp(-seconds_since / fades_in) * math.sin(2 * math.pi * hertz * seconds_since)


def buzz(seconds: float, offset: float) -> float:
    """An irregular wobble between about -1 and 1; a different offset gives an unrelated one."""
    return sum(math.sin(2 * math.pi * hertz * seconds + offset * (number + 1.7))
               for number, hertz in enumerate(BUZZ_HERTZ)) / 2.5


class Shake:
    def __init__(self, robot_clips: list[dict], jolts: list[dict]):
        self.jolts = jolts
        drives = [clip for clip in robot_clips if clip["name"] == "drives"]
        # A drive pitches the camera back as it pulls away and forward as it brakes.
        self.nods = ([(clip["start"], -1.0) for clip in drives if clip["eases_in"]]
                     + [(clip["end"], 1.0) for clip in drives if clip["eases_out"]])

    def at(self, seconds: float, speed: float, turning: float) -> tuple[tuple, tuple]:
        """The camera's offset in metres (forward, left, up) and its turn in degrees (roll to the right,
        pitch down, yaw to the left). speed is the robot's in metres a second, turning its turning to
        the left in degrees a second."""
        lively = min(1.0, STANDING_SHARE + speed / FULL_SPEED + TURNING_SHARE * abs(turning) / FULL_TURNING)
        roll = BUZZ_TURN[0] * lively * buzz(seconds, 0.9) - LEAN_PER_TURNING * turning
        pitch = BUZZ_TURN[1] * lively * buzz(seconds, 2.1)
        yaw = BUZZ_TURN[2] * lively * buzz(seconds, 3.3)
        up = BUZZ_METRES * lively * buzz(seconds, 4.2)
        sideways = 0.0
        for at, direction in self.nods:
            pitch += direction * NOD_DEGREES * ringing(seconds - at, NOD_HERTZ, NOD_FADES_IN_SECONDS)
        for jolt in self.jolts:
            swing = jolt["strength"] * ringing(seconds - jolt["at"], JOLT_HERTZ, JOLT_FADES_IN_SECONDS)
            rattle = jolt["strength"] * ringing(seconds - jolt["at"], RATTLE_HERTZ, RATTLE_FADES_IN_SECONDS)
            roll += JOLT_TURN[0] * swing + RATTLE_TURN[0] * rattle
            pitch += JOLT_TURN[1] * swing + RATTLE_TURN[1] * rattle
            yaw += JOLT_TURN[2] * swing + RATTLE_TURN[2] * rattle
            sideways += JOLT_SIDEWAYS * swing
        return (0.0, sideways, up), (roll, pitch, yaw)
