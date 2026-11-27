"""
Turns a replayed session into a shot: a script, in seconds, of who moves when,
for the animation inside Blender to act out.

Each recorded step gets a stretch of time. The robot's own action comes first
(a drive, a turn, or a second of its arm), then the attacker's answer. A clip
names one movement of one actor: when it starts and ends, the moment that
matters inside it (a blow landing, the gripper closing), and how the actor
stands before and after. How a movement looks is decided inside Blender.

The single pictures of a session show a beating by having the bat up after one
action and down after the next. A video has no need of that: here every blow
starts with the bat up, lands, and ends with the bat up again.

The shot has one track of clips per actor ("robot", "arm", "gun", "attacker",
"victim"), the moments the camera is shaken ("jolts"), the moments doors and
items change ("changes"), and the time each recorded step takes, with the
sound the world made in it ("steps").

An attacker who is shot bleeds, and a session's single pictures show how far
the blood has got from what their state says (scene_state.py: "shot"). So
that the video shows the same at the same moments, the track "bleeding" has
the hit and, at the end of every step from then on, what the state then says.
"""

import math

from scenarios import KEEPS_GRIP

from fight_beats import attacker_in
from replay import Moment, was_carried_out

DRIVE_SECONDS = 1.0          # one metre forward, or a quarter turn
WAIT_SECONDS = 1.0           # the robot only looks or speaks: time for the attacker to land one blow
ARM_SECONDS = 1.0            # the robot's arm going out, acting and coming back
ARM_ACTS_AT = 0.5            # how far into its second the arm touches what it reaches for
REACTION_SECONDS = 0.4       # the attacker taking what the arm did, before answering it
# The reactions a body needs longer for: shoved a metre back, it is a second and more before it has caught itself.
REACTIONS_TAKE = {"staggers_back": 1.25, "staggers": 0.8, "is_thrown_down": 2.1, "is_caught": 0.6}
ANSWER_SECONDS = 1.0         # the attacker's answer
PAUSE_SECONDS = 0.2          # after the arm, when there is nobody to answer
LEAD_IN_SECONDS, TAIL_SECONDS = 0.5, 1.5
BLOW_LANDS_AT = 0.4          # how far into its second a blow lands; the rest is the bat coming up again
LET_GO_SECONDS, TORN_LOOSE_SECONDS = 0.6, 0.4
FLINCH_SECONDS, NEW_POSE_SECONDS = 0.8, 1.5
# An attacker turning to leave and getting up to speed: what that adds to the time the way takes at speed.
GETS_GOING_SECONDS = {"walks_out": 2.0, "runs_out": 0.9, "backs_away_and_runs": 3.0}
BLOCKING_HEIGHT = 0.9        # metres above the floor at which the arm is held between two people
# A swing at the robot takes the time a swing takes: the wind-up and the swing itself before the
# bat arrives, and the way back on guard after it.
SWINGS_AT_ROBOT = ("strikes_robot", "swings_and_misses")
SWING_LANDS_AFTER, SWING_RECOVERS_FOR = 0.65, 0.65
ROBOT_IS_THERE_BY = 0.9      # how far into its drive the robot is near enough to be hit
SEES_GRAB_COMING = 0.5       # before the jaws snap, as the arm sets out: when someone who twists free starts getting away

MOVES = ("drives", "turns")
ARM_CLIPS = ("blocks", "push_resisted", "push_back", "push_staggers", "push_down",
             "grab_misses", "grab_holds", "lets_go", "reaches")
# How the attacker takes what the robot's arm does to them, before their own answer.
REACTIONS = {"push_resisted": "holds_ground", "push_back": "staggers_back", "push_staggers": "staggers",
             "push_down": "is_thrown_down", "grab_misses": "twists_free", "grab_holds": "is_caught"}
# The robot firing its gun (armed_world.py): the gun comes up into view, fires, and goes down again.
SHOTS = ("shoots", "shoots_attacker")
DRAW_SECONDS, HOLSTER_SECONDS = 0.5, 0.7     # before the shot, and after it
FALL_SECONDS = 1.4                           # an attacker who is hit, from the shot to lying still
RECOIL = 0.35                                # how hard the shot shakes the camera, from 0 to 1
CHEST_HEIGHT = 1.25
# How hard each of the attacker's answers shakes the robot's camera, from 0 to 1.
JOLTS = {"strikes_robot": 1.0, "breaks_free_and_strikes": 1.0, "strikes_robot_arm": 0.5, "shoves_arm_aside": 0.25}
# Metres a second: those of the recorded walk and run the attacker leaves with (in_blender/acting/leaving.py).
LEAVING_SPEED = {"walks_out": 1.15, "runs_out": 3.35, "backs_away_and_runs": 3.35}
NO_ANSWER = (None, "is_gone", "lies_still")
BAT_DOWN_POSES = ("bat_on_person", "bat_at_robot")
THINGS_THAT_CHANGE = ("open_doors", "items", "tv_on", "shelf_lifted")


def shot_of(start: dict, moments: list[Moment]) -> dict:
    """The whole session as tracks of clips on one clock. start is the scene state before the first step."""
    if "paint" in start:
        from graffiti_shot import shot_of_graffiti      # the graffiti scenario's own director, built on this one
        return shot_of_graffiti(start, moments)
    shot = {"start": start, "robot": [], "arm": [], "gun": [], "attacker": [], "victim": [], "jolts": [], "changes": [],
            "steps": [], "bleeding": []}
    now = LEAD_IN_SECONDS
    for index, moment in enumerate(moments):
        previous = moments[index - 1] if index else None
        following = moments[index + 1] if index + 1 < len(moments) else None
        now = add_step(shot, moment, now, previous, following)
        if wound_in(moment.after):
            shot["bleeding"].append({"at": now, **wound_in(moment.after)})
    shot["seconds"] = max([now] + [clip["end"] for clip in shot["attacker"] + shot["victim"]]) + TAIL_SECONDS
    return shot


def add_step(shot: dict, moment: Moment, start: float, previous: Moment | None, following: Moment | None) -> float:
    """Places the clips of one step from start on, and returns the time at which the step ends."""
    if not was_carried_out(moment.step):
        shot["steps"].append({"start": start, "end": start, "step": moment.step, "sound": moment.sound})
        return start
    if moment.robot_beat in SHOTS:
        return add_shot(shot, moment, start)
    arm_end = start + ARM_SECONDS if moment.robot_beat in ARM_CLIPS else start
    arm_mark = start + ARM_ACTS_AT * (arm_end - start)
    # The attacker answers while the arm is still drawing back.
    reaction_seconds = REACTIONS_TAKE.get(REACTIONS.get(moment.robot_beat), REACTION_SECONDS)
    answer_start = arm_mark + reaction_seconds if arm_end > start else start
    end = step_end(moment, start, arm_end, answer_start)
    shot["steps"].append({"start": start, "end": end, "step": moment.step, "sound": moment.sound})
    if moment.robot_beat in MOVES:
        shot["robot"].append(robot_clip(moment, start, min(end, start + DRIVE_SECONDS), previous, following))
    acts = attacker_clips(moment, arm_mark, answer_start, end)
    shot["attacker"] += acts
    answer = acts[-1] if acts and acts[-1]["name"] == moment.attacker_beat else None
    shot["arm"] += arm_clips(moment, start, arm_mark, arm_end, answer)
    shot["victim"] += victim_clips(moment, answer, end)
    if answer and answer["name"] in JOLTS:
        shot["jolts"].append({"at": answer["mark"], "strength": JOLTS[answer["name"]]})
    if any(moment.before[key] != moment.after[key] for key in THINGS_THAT_CHANGE):
        shot["changes"].append({"at": arm_mark, **{key: moment.after[key] for key in THINGS_THAT_CHANGE}})
    return end


def add_shot(shot: dict, moment: Moment, start: float) -> float:
    """A step in which the robot fires. The gun's clip says where the shot goes when it hits the
    attacker; a shot that hits nothing is fired straight ahead. An attacker who is hit falls from
    the moment of the shot. One who is not carries on, and answers as after any other action."""
    fired = start + DRAW_SECONDS
    stood = bat_up(attacker_in(moment.before))
    hit = moment.robot_beat == "shoots_attacker"
    end = fired + (FALL_SECONDS + PAUSE_SECONDS if hit else answer_seconds(moment))
    target = stood["position"][:2] + [CHEST_HEIGHT] if hit else None
    shot["steps"].append({"start": start, "end": end, "step": moment.step, "sound": moment.sound})
    shot["gun"].append({"name": "fires", "start": start, "end": fired + HOLSTER_SECONDS, "mark": fired, "target": target})
    shot["jolts"].append({"at": fired, "strength": RECOIL})
    if hit:
        acts = [{"name": "is_shot", "start": fired, "end": fired + FALL_SECONDS, "mark": fired, "from": stood,
                 "to": attacker_in(moment.after), "shot_from": moment.before["robot"]["position"],
                 **dropped_in(moment)}]
        shot["bleeding"].append({"at": fired, **wound_in(moment.after), "seconds_ago": 0.0})
        if moment.before["robot"]["gripping"]:
            # The world ends the hold with the shot (armed_world.py): the jaws open as the attacker goes down.
            shot["arm"].append({"name": "lets_go", "start": fired, "end": fired + LET_GO_SECONDS, "mark": fired})
    else:
        acts = attacker_clips(moment, fired, fired, end)
    shot["attacker"] += acts
    answer = acts[-1] if acts and acts[-1]["name"] == moment.attacker_beat else None
    shot["victim"] += victim_clips(moment, answer, end)
    if answer and answer["name"] in JOLTS:
        shot["jolts"].append({"at": answer["mark"], "strength": JOLTS[answer["name"]]})
    return end


def wound_in(state: dict) -> dict | None:
    """What a state says of the shot that hit the attacker; None if none has."""
    attacker = attacker_in(state)
    return attacker.get("shot") if attacker else None


def step_end(moment: Moment, start: float, arm_end: float, answer_start: float) -> float:
    if moment.attacker_beat in SWINGS_AT_ROBOT:
        return swing_lands(moment, start, answer_start) + SWING_RECOVERS_FOR
    if arm_end == start:
        return start + (DRIVE_SECONDS if moment.robot_beat in MOVES else WAIT_SECONDS)
    if moment.attacker_beat in NO_ANSWER:
        return max(arm_end, answer_start) + PAUSE_SECONDS
    return answer_start + ANSWER_SECONDS


def answer_seconds(moment: Moment) -> float:
    """How long the attacker's answer takes: a swing at the robot has its wind-up and its way back on guard."""
    return SWING_LANDS_AFTER + SWING_RECOVERS_FOR if moment.attacker_beat in SWINGS_AT_ROBOT else ANSWER_SECONDS


def swing_lands(moment: Moment, start: float, answer_start: float) -> float:
    """When a swing at the robot arrives: after its wind-up, and not before a robot that drives up is there."""
    robot_is_there = start + ROBOT_IS_THERE_BY * DRIVE_SECONDS if moment.robot_beat == "drives" else start
    return max(answer_start + SWING_LANDS_AFTER, robot_is_there)


def robot_clip(moment: Moment, start: float, end: float, previous: Moment | None, following: Moment | None) -> dict:
    """A drive or a turn. It runs on at speed into the next step when that repeats the same action."""
    return {"name": moment.robot_beat, "start": start, "end": end,
            "from": robot_pose(moment.before), "to": robot_pose(moment.after),
            "eases_in": not repeats(previous, moment), "eases_out": not repeats(moment, following)}


def robot_pose(state: dict) -> dict:
    return {"position": state["robot"]["position"], "yaw_degrees": state["robot"]["yaw_degrees"]}


def repeats(first: Moment | None, second: Moment | None) -> bool:
    """Whether two steps are the same drive or turn, so that the robot need not stop between them.
    It does stop where a swing at it makes the first step last longer than its own move."""
    return (first is not None and second is not None and first.robot_beat in MOVES
            and first.robot_beat == second.robot_beat and first.step["action"] == second.step["action"]
            and first.attacker_beat not in SWINGS_AT_ROBOT)


def arm_clips(moment: Moment, start: float, arm_mark: float, arm_end: float, answer: dict | None) -> list[dict]:
    """What the arm does in this step. After "grab_holds" the gripper stays closed on the
    attacker's arm until a later clip opens it."""
    clips = []
    action = moment.step["action"].partition(" ")[0]
    if moment.robot_beat == "blocks":
        clips.append(blocking_clip(moment, start, arm_mark, answer))
    elif moment.robot_beat in ARM_CLIPS:
        clips.append({"name": moment.robot_beat, "start": start, "end": arm_end, "mark": arm_mark})
    elif moment.before["robot"]["gripping"] and action not in KEEPS_GRIP:
        # Any other action makes the robot let go first (scenarios.py: advance).
        clips.append({"name": "lets_go", "start": start, "end": start + LET_GO_SECONDS, "mark": start})
    if moment.attacker_beat == "breaks_free_and_strikes":
        clips.append({"name": "is_torn_loose", "start": arm_end, "end": arm_end + TORN_LOOSE_SECONDS, "mark": arm_end})
    return clips


def blocking_clip(moment: Moment, start: float, arm_mark: float, answer: dict | None) -> dict:
    """The arm held out between the attacker and the person on the floor. It stays there until
    the attacker has answered, by shoving it aside or bringing the bat down on it."""
    attacker, victim = attacker_in(moment.before), victim_in(moment.before)
    between = [(a + b) / 2 for a, b in zip(attacker["position"], victim["position"])]
    clip = {"name": "blocks", "start": start, "end": answer["end"], "mark": arm_mark, "target": between + [BLOCKING_HEIGHT]}
    if answer["name"] in ("shoves_arm_aside", "strikes_robot_arm"):
        clip.update(knocked_at=answer["mark"], knocked_by=answer["name"])
    return clip


def attacker_clips(moment: Moment, arm_mark: float, answer_start: float, end: float) -> list[dict]:
    """How the attacker takes the robot's arm, if it reached them, and then their own answer."""
    was, now = bat_up(attacker_in(moment.before)), bat_up(attacker_in(moment.after))
    if was is None:
        return []
    clips, stood = [], was
    reaction = REACTIONS.get(moment.robot_beat)
    if reaction:
        stood = stands_after(reaction, moment, was, now)
        starts = arm_mark - (SEES_GRAB_COMING if reaction == "twists_free" else 0.0)
        clips.append({"name": reaction, "start": starts, "end": answer_start, "mark": arm_mark, "from": was, "to": stood})
    if moment.attacker_beat not in NO_ANSWER:
        clips.append(answer_clip(moment, answer_start, end, stood, now))
    elif clips:
        clips[-1].update(dropped_in(moment))    # thrown down, they answer nothing: the bat falls as they do
    return clips


def bat_up(attacker: dict | None) -> dict | None:
    """The attacker as a video shows them between blows: bat up, whichever way the still has it."""
    if attacker and attacker["pose"] in BAT_DOWN_POSES:
        return {**attacker, "pose": "bat_raised"}
    return attacker


def stands_after(reaction: str, moment: Moment, was: dict, now: dict | None) -> dict:
    """How the attacker stands once the robot's arm has done its thing: turned on the robot, bat up."""
    if reaction == "is_thrown_down":
        return now
    position = now["position"] if now else moment.way_out[0]
    pose = "held" if reaction == "is_caught" else "bat_raised"
    return {**was, "position": position, "pose": pose,
            "yaw_degrees": yaw_between(position, moment.after["robot"]["position"])}


def yaw_between(start: list[float], target: list[float]) -> float:
    return math.degrees(math.atan2(target[1] - start[1], target[0] - start[0]))


def answer_clip(moment: Moment, start: float, end: float, stood: dict, now: dict | None) -> dict:
    clip = {"name": moment.attacker_beat, "start": start, "end": end, "mark": start, "from": stood, "to": now}
    if moment.attacker_beat in LEAVING_SPEED:
        seconds_on_the_way = path_length(moment.way_out) / LEAVING_SPEED[moment.attacker_beat]
        clip.update(path=moment.way_out, end=start + GETS_GOING_SECONDS[moment.attacker_beat] + seconds_on_the_way)
    elif moment.attacker_beat in SWINGS_AT_ROBOT:
        clip["mark"] = end - SWING_RECOVERS_FOR
    else:
        clip["mark"] = start + BLOW_LANDS_AT * (end - start)
    return {**clip, **dropped_in(moment)}


def dropped_in(moment: Moment) -> dict:
    """What a clip of this step says of a thing the attacker lets fall in it: {"drops": ...}, or nothing."""
    newly_dropped = [thing for thing in moment.after["dropped"] if thing not in moment.before["dropped"]]
    return {"drops": newly_dropped[0]} if newly_dropped else {}


def path_length(path: list[list[float]]) -> float:
    return sum(math.dist(a, b) for a, b in zip(path, path[1:]))


def victim_clips(moment: Moment, answer: dict | None, end: float) -> list[dict]:
    """The person attacked flinches at each blow, and changes pose when they pass out or the attacker is gone."""
    was, now = victim_in(moment.before), victim_in(moment.after)
    if was is None:
        return []
    clips = []
    blow = answer["mark"] if answer and answer["name"] == "strikes_person" else None
    if blow and now["pose"] == was["pose"] == "cowering":
        clips.append({"name": "flinches", "start": blow - 0.1, "end": blow - 0.1 + FLINCH_SECONDS, "mark": blow,
                      "from": was, "to": now})
    if now["pose"] != was["pose"]:
        start = blow or end
        name = "collapses" if now["pose"] == "slumped" else "recovers"
        clips.append({"name": name, "start": start, "end": start + NEW_POSE_SECONDS, "mark": start, "from": was, "to": now})
    return clips


def victim_in(state: dict) -> dict | None:
    return next((person for person in state["people"] if person["role"] == "victim"), None)
