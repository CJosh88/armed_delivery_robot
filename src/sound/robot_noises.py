"""
The noises the robot makes itself: its drive, its arm and its gun. All of them
are on the robot, a hand's breadth from its microphone.

The gun's cue is the shot itself, a real one (takes.json: "gunshot"), at the
clip's mark, where the picture has the flash. The spent case is not drawn, but
it is heard: it lands on the floor as long after the shot as a fall from the
gun's height takes.
"""

from sound.cue import Cue

TURN_STRENGTH = 0.8             # a turn on the spot against a drive
# What the arm is heard doing at the mark of each of its clips (director.py: ARM_CLIPS): the noise and its strength.
ARM_TOUCHES = {"push_resisted": ("shove", 0.7), "push_back": ("shove", 1.0), "push_staggers": ("shove", 1.0),
               "push_down": ("shove", 1.4), "grab_misses": ("gripper", 1.0), "grab_holds": ("gripper", 1.0),
               "lets_go": ("gripper", 0.7), "is_torn_loose": ("gripper", 0.8)}
MOUNT_PUTS_AWAY_AFTER = 0.30    # seconds after the shot (in_blender/robot_body/gun_acts.py: STAYS_UP)
CASE_LANDS_AFTER = 0.45         # seconds a spent case falls from the gun, a metre above the floor


def of_drive(clips: list[dict]) -> list[Cue]:
    """The drive runs for as long as the robot drives or turns. Clips that follow each other
    without a stop are heard as one run (mixing.py fades one into the next)."""
    return [Cue("drive", clip["start"], until=clip["end"], strength=TURN_STRENGTH if clip["name"] == "turns" else 1.0)
            for clip in clips]


def of_arm(clips: list[dict]) -> list[Cue]:
    cues = []
    for clip in clips:
        cues.append(Cue("servo", clip["start"]))
        if clip["name"] in ARM_TOUCHES:
            noise, strength = ARM_TOUCHES[clip["name"]]
            cues.append(Cue(noise, clip["mark"], strength=strength))
    return cues


def of_gun(clips: list[dict]) -> list[Cue]:
    cues = []
    for clip in clips:
        fired = clip["mark"]
        cues += [Cue("servo", clip["start"]), Cue("gunshot", fired), Cue("casing", fired + CASE_LANDS_AFTER),
                 Cue("servo", fired + MOUNT_PUTS_AWAY_AFTER)]
    return cues
