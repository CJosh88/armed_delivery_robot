"""
The noises of the people: the man with the bat (or the sign, or the spray can)
and the worker he beats. Each comes from where the person stands.

Nobody speaks here. What is heard of them is what a body does: blows, steps,
a fall, a cry of pain, a shout without words. The protester's chant and the
worker's "Help me, please." have no recording yet and are not heard.
"""

import math

from sound.cue import ON_THE_ROBOT, Cue

SWING_IS_HEARD_BEFORE = 0.12    # seconds before a blow lands at which the bat is heard coming
# What is heard at the mark of the attacker's clips (director.py): the noise, its strength, and
# whether it is on the robot (a bat landing on it) or where he stands.
HIM, ROBOT = "him", "robot"
AT_THE_MARK = {"strikes_person": ("hit_body", 1.0, HIM), "strikes_robot": ("hit_robot", 1.0, ROBOT),
               "breaks_free_and_strikes": ("hit_robot", 1.0, ROBOT), "strikes_robot_arm": ("hit_robot", 0.6, ROBOT),
               "shoves_arm_aside": ("shove", 0.7, ROBOT), "staggers_back": ("scuffle", 1.0, HIM),
               "staggers": ("scuffle", 1.0, HIM), "holds_ground": ("scuffle", 0.6, HIM),
               "twists_free": ("scuffle", 0.8, HIM), "is_caught": ("scuffle", 0.8, HIM),
               "is_thrown_down": ("scuffle", 1.0, HIM)}
SWINGS = ("strikes_person", "strikes_robot", "breaks_free_and_strikes", "strikes_robot_arm", "swings_and_misses")
# Someone shot or thrown down is heard landing: by the pose he ends up in, the seconds after the mark at
# which he meets the floor or the wall, and how hard. Read off the replays (in_blender/acting/shot_down.py,
# thrown_down.py, down_the_wall.py make the movement).
GOES_DOWN = ("is_shot", "is_thrown_down")
ON_HIS_BACK = "knocked_down"
LANDS = {ON_HIS_BACK: ((0.7, 1.0),), "fallen_onto_wall": ((0.4, 0.7), (1.2, 0.8)),
         "slumped_against_wall": ((0.4, 0.8), (1.3, 0.6))}
REELS_FOR, REELS_IF_THROWN = 0.6, 0.8   # thrown this many metres onto his back, he stumbles that long before he falls
THING_LANDS_AFTER = 0.45        # seconds a bat, a sign or a can falls from the hand that lets go of it
DROPPED = {"bat": "bat_drop", "can": "can_drop"}
# Seconds from one footfall to the next, and the noise of each, for the ways he goes on his feet.
WALKS, RUNS = ("step_walk", 0.52), ("step_run", 0.30)
ON_FOOT = {"walks": WALKS, "comes_at_robot": WALKS, "walks_out": WALKS, "runs_out": RUNS, "backs_away_and_runs": RUNS}
STRUGGLES_EVERY = 0.5           # seconds between the scuffs of someone pulling at the gripper


def of_attacker(clips: list[dict]) -> list[Cue]:
    cues = []
    for clip in clips:
        name, where = clip["name"], clip["from"]["position"]
        if name in SWINGS:
            cues.append(Cue("whoosh", clip["mark"] - SWING_IS_HEARD_BEFORE, where))
        if name in AT_THE_MARK:
            noise, strength, place = AT_THE_MARK[name]
            cues.append(Cue(noise, clip["mark"], where if place == HIM else ON_THE_ROBOT, strength=strength))
        if name in GOES_DOWN:
            cues += landings(clip)
        if name == "shouts_at_robot":
            cues.append(Cue("shout", clip["start"], where))
        if name == "struggles":
            cues += [Cue("scuffle", moment, where, strength=0.7) for moment in moments(clip["start"], clip["end"], STRUGGLES_EVERY)]
        if name == "sprays":
            cues.append(Cue("spray", clip["start"], where, until=clip["end"]))
        if name in ON_FOOT:
            cues += footfalls(clip, *ON_FOOT[name])
        if "drops" in clip:
            cues.append(Cue(DROPPED[clip["drops"]["what"]], clip["mark"] + THING_LANDS_AFTER, clip["drops"]["position"]))
    return cues


def of_victim(clips: list[dict]) -> list[Cue]:
    """The worker cries out as a blow lands on him, and is heard going limp when he passes out."""
    cues = []
    for clip in clips:
        where = clip["from"]["position"]
        if clip["name"] == "flinches":
            cues.append(Cue("pain_cry", clip["mark"], where))
        if clip["name"] == "collapses":
            cues.append(Cue("body_fall", clip["mark"] + 0.5, where, strength=0.5))
    return cues


def landings(clip: dict) -> list[Cue]:
    """The thuds of someone going down: onto his back, or against a wall and down it."""
    stood, lies = clip["from"], clip["to"]
    thrown_far = clip["name"] == "is_thrown_down" and math.dist(stood["position"], lies["position"]) >= REELS_IF_THROWN
    later = REELS_FOR if thrown_far and lies["pose"] == ON_HIS_BACK else 0.0
    return [Cue("body_fall", clip["mark"] + later + after, lies["position"], strength=strength)
            for after, strength in LANDS[lies["pose"]]]


def footfalls(clip: dict, noise: str, stride: float) -> list[Cue]:
    """One cue for every step of someone going from where a clip has him to where it leaves him."""
    way = clip.get("path") or [clip["from"]["position"], (clip["to"] or clip["from"])["position"]]
    if math.dist(way[0], way[-1]) < 0.3:
        return []
    takes = clip["end"] - clip["start"]
    return [Cue(noise, moment, place_on(way, (moment - clip["start"]) / takes))
            for moment in moments(clip["start"], clip["end"], stride)]


def moments(start: float, end: float, every: float) -> list[float]:
    return [start + number * every for number in range(1, int((end - start) / every) + 1)]


def place_on(way: list[list[float]], along: float) -> list[float]:
    """The place a fraction of the way along a path of straight stretches."""
    lengths = [math.dist(a, b) for a, b in zip(way, way[1:])]
    left = along * sum(lengths)
    for (a, b), length in zip(zip(way, way[1:]), lengths):
        if left <= length and length > 0.0:
            return [a[0] + (b[0] - a[0]) * left / length, a[1] + (b[1] - a[1]) * left / length]
        left -= length
    return list(way[-1])
