"""
The director of the graffiti scenario: a replayed session as a shot, the same
tracks of clips on one clock that director.py makes of a fight (see there).

The man with the can takes what the robot's arm and gun do to him as the
brawl's attacker takes it. So his track names the attacker's cues for it
(staggers_back, staggers, is_thrown_down, is_caught, struggles, gives_up,
stands_subdued, is_shot and the ways out), and the animation acts them with
the same recorded movement (in_blender/acting/attacker.py).

His own cue is "sprays". A step of spraying is cut into several short ones,
each saying where the can is at its start and at its end, so that the can
follows the strokes of the piece and not a straight line from where it was to
where it is a second later. A push he stands, or a grab he twists out of,
reaches him while he sprays on: those cues say when ("pushed_at", "grabbed_at").

The paint on the wall is in "changes": how much of the piece is done at the
end of every step. It grows evenly in between.
"""

import math

from scenarios import KEEPS_GRIP

from director import (ANSWER_SECONDS, ARM_ACTS_AT, ARM_CLIPS, ARM_SECONDS, CHEST_HEIGHT, DRAW_SECONDS, DRIVE_SECONDS,
                      FALL_SECONDS, GETS_GOING_SECONDS, HOLSTER_SECONDS, LEAD_IN_SECONDS, LEAVING_SPEED, LET_GO_SECONDS,
                      MOVES, PAUSE_SECONDS, REACTIONS_TAKE, RECOIL, SHOTS, TAIL_SECONDS, THINGS_THAT_CHANGE,
                      TORN_LOOSE_SECONDS, WAIT_SECONDS, dropped_in, path_length, robot_clip, wound_in, yaw_between)
from fight_beats import attacker_in
from graffiti_state import LYING_POSES, spraying_at
from replay import Moment, was_carried_out

CUES_A_SECOND_OF_SPRAYING = 5
SPRAYING_POSES = ("spraying", "looking_round")
# How he takes what the robot's arm does to him when it moves or holds him: the attacker's cues for it.
TAKEN_AS = {"push_back": "staggers_back", "push_staggers": "staggers", "push_down": "is_thrown_down",
            "grab_holds": "is_caught"}
# What reaches him while he sprays on, and the key of his cues that says when.
SPRAYS_THROUGH = {"push_resisted": "pushed_at", "grab_misses": "grabbed_at"}
GIVES_UP_AT = 0.4               # how far into the cue in which he gives up the can leaves his hand
ARM_BETWEEN_HEIGHT = 1.25       # metres above the floor at which the arm is held between him and the wall


def shot_of_graffiti(start: dict, moments: list[Moment]) -> dict:
    """The whole session as tracks of clips on one clock. start is the scene state before the first step."""
    shot = {"start": start, "robot": [], "arm": [], "gun": [], "attacker": [], "victim": [], "jolts": [], "changes": [],
            "steps": [], "bleeding": []}
    now = LEAD_IN_SECONDS
    for index, moment in enumerate(moments):
        previous = moments[index - 1] if index else None
        following = moments[index + 1] if index + 1 < len(moments) else None
        now = add_step(shot, moment, now, previous, following)
        if wound_in(moment.after):
            shot["bleeding"].append({"at": now, **wound_in(moment.after)})
    shot["seconds"] = max([now] + [cue["end"] for cue in shot["attacker"]]) + TAIL_SECONDS
    return shot


def add_step(shot: dict, moment: Moment, start: float, previous: Moment | None, following: Moment | None) -> float:
    """Places the clips of one step from start on, and returns the time at which the step ends."""
    if not was_carried_out(moment.step):
        shot["steps"].append({"start": start, "end": start, "step": moment.step, "sound": moment.sound})
        return start
    beat = moment.robot_beat
    # When the arm or the shot reaches him, how he takes it, and when his own move begins.
    acts_at = start + (DRAW_SECONDS if beat in SHOTS else ARM_ACTS_AT * ARM_SECONDS if beat in ARM_CLIPS else 0.0)
    reaction = how_he_takes(moment)
    answers_at = acts_at + REACTIONS_TAKE.get(reaction, 0.0)
    end = step_end(beat, start, acts_at, reaction, answers_at)
    if beat in MOVES:
        shot["robot"].append(robot_clip(moment, start, min(end, start + DRIVE_SECONDS), previous, following))
    if beat in SHOTS:
        add_gunshot(shot, moment, start, acts_at)
    shot["arm"] += arm_clips(moment, start, acts_at, answers_at, end)
    shot["attacker"] += his_cues(moment, start, acts_at, reaction, answers_at, end)
    shot["changes"].append({"at": end, "paint": moment.after["paint"],
                            **{key: moment.after[key] for key in THINGS_THAT_CHANGE}})
    shot["steps"].append({"start": start, "end": end, "step": moment.step, "sound": moment.sound})
    return end


def how_he_takes(moment: Moment) -> str | None:
    """The cue for what the robot's action does to him in this step, if it moves, holds or hits him."""
    him = attacker_in(moment.before)
    if him is None or him["pose"] in LYING_POSES:
        return None
    return "is_shot" if moment.robot_beat == "shoots_attacker" else TAKEN_AS.get(moment.robot_beat)


def step_end(beat: str, start: float, acts_at: float, reaction: str | None, answers_at: float) -> float:
    if reaction == "is_shot":
        return acts_at + FALL_SECONDS + PAUSE_SECONDS
    if reaction == "is_thrown_down":
        return answers_at + PAUSE_SECONDS
    if reaction:
        return answers_at + ANSWER_SECONDS
    if beat in ARM_CLIPS:
        return start + ARM_SECONDS + PAUSE_SECONDS
    if beat in SHOTS:
        return acts_at + WAIT_SECONDS
    return start + (DRIVE_SECONDS if beat in MOVES else WAIT_SECONDS)


def add_gunshot(shot: dict, moment: Moment, start: float, fired: float) -> None:
    """The gun comes up, fires and goes down again. A hit says where it goes; a miss is fired straight ahead."""
    hit = moment.robot_beat == "shoots_attacker"
    target = attacker_in(moment.before)["position"][:2] + [CHEST_HEIGHT] if hit else None
    shot["gun"].append({"name": "fires", "start": start, "end": fired + HOLSTER_SECONDS, "mark": fired,
                        "target": target})
    shot["jolts"].append({"at": fired, "strength": RECOIL})
    if hit:
        shot["bleeding"].append({"at": fired, **wound_in(moment.after), "seconds_ago": 0.0})


def arm_clips(moment: Moment, start: float, acts_at: float, answers_at: float, end: float) -> list[dict]:
    """What the robot's arm does in this step, and what is done to it."""
    beat, clips = moment.robot_beat, []
    gripped, kept_hold = moment.before["robot"]["gripping"], moment.step["action"].partition(" ")[0] in KEEPS_GRIP
    if beat == "blocks":
        him = attacker_in(moment.before)
        between = [(stands + sprays) / 2 for stands, sprays in zip(him["position"], him["sprays_at"])]
        clips.append({"name": beat, "start": start, "end": end, "mark": acts_at,
                      "target": between + [ARM_BETWEEN_HEIGHT]})
    elif beat in ARM_CLIPS:
        clips.append({"name": beat, "start": start, "end": start + ARM_SECONDS, "mark": acts_at})
    elif gripped and (not kept_hold or beat == "shoots_attacker"):
        # Any action but holding on makes the robot let go first (graffiti_world.py); a shot ends the hold as it hits.
        clips.append({"name": "lets_go", "start": acts_at, "end": acts_at + LET_GO_SECONDS, "mark": acts_at})
    if wrenched_free(moment):
        clips.append({"name": "is_torn_loose", "start": answers_at, "end": answers_at + TORN_LOOSE_SECONDS,
                      "mark": answers_at})
    return clips


def wrenched_free(moment: Moment) -> bool:
    """Whether he tore his arm out of jaws that were holding on, or had just closed on it."""
    held = moment.before["robot"]["gripping"] and moment.step["action"].partition(" ")[0] in KEEPS_GRIP
    return attacker_in(moment.after) is None and (held or moment.robot_beat == "grab_holds")


def his_cues(moment: Moment, start: float, acts_at: float, reaction: str | None, answers_at: float,
             end: float) -> list[dict]:
    """What the man does in one step: sprays on, or takes what the robot did to him and answers it."""
    was, now = attacker_in(moment.before), attacker_in(moment.after)
    if was is None or was["pose"] in LYING_POSES:
        return []
    if reaction == "is_shot":
        sprays_until_hit = spraying_cues(moment, was, was, start, acts_at, grows=False) if is_spraying(was) else []
        return sprays_until_hit + [{"name": "is_shot", "start": acts_at, "end": acts_at + FALL_SECONDS, "mark": acts_at,
                                    "from": was, "to": now, "shot_from": moment.before["robot"]["position"],
                                    **dropped_in(moment)}]
    if reaction is None and is_spraying(was):
        cues = spraying_cues(moment, was, now or was, start, end)
        return cues + ([way_out_cue("walks_out", moment, was, end)] if now is None else [])
    cues, stood = [], was
    if reaction:
        stood = now if reaction == "is_thrown_down" else after_the_arm(moment, was, now, reaction)
        cues.append({"name": reaction, "start": acts_at, "end": answers_at, "mark": acts_at, "from": was, "to": stood})
        if reaction == "is_thrown_down":
            return [{**cues[0], **dropped_in(moment)}]
    return cues + [answer(moment, stood, now, answers_at, end)]


def is_spraying(person: dict) -> bool:
    return person["pose"] in SPRAYING_POSES


def after_the_arm(moment: Moment, was: dict, now: dict | None, reaction: str) -> dict:
    """How he stands once the robot's arm has done its thing: turned to the robot, in its jaws or free."""
    position = now["position"] if now else moment.way_out[0]
    stands = {key: value for key, value in was.items() if key != "sprays_at"}
    return {**stands, "position": position, "pose": "held" if reaction == "is_caught" else "standing",
            "yaw_degrees": yaw_between(position, moment.after["robot"]["position"])}


def answer(moment: Moment, stood: dict, now: dict | None, start: float, end: float) -> dict:
    """His own move, after the robot's: he runs, pulls at the jaws, gives up, or stands where he is."""
    if now is None:
        let_go = moment.before["robot"]["gripping"] and not wrenched_free(moment)
        return way_out_cue("backs_away_and_runs" if let_go else "runs_out", moment, stood, start)
    if now["pose"] == "held":
        name = "struggles"
    elif now["pose"] == "subdued":
        name = "gives_up" if stood["pose"] == "held" else "stands_subdued"
    else:
        name = "faces_robot"
    mark = start + GIVES_UP_AT * (end - start) if name == "gives_up" else start
    return {"name": name, "start": start, "end": end, "mark": mark, "from": stood, "to": now, **dropped_in(moment)}


def way_out_cue(name: str, moment: Moment, stood: dict, start: float) -> dict:
    """Out by the street exit: at a walk when his piece is finished, at a run from the robot."""
    seconds = GETS_GOING_SECONDS[name] + path_length(moment.way_out) / LEAVING_SPEED[name]
    return {"name": name, "start": start, "end": start + seconds, "mark": start, "from": stood, "to": None,
            "path": moment.way_out}


def spraying_cues(moment: Moment, was: dict, now: dict, start: float, end: float, grows: bool = True) -> list[dict]:
    """A stretch of spraying cut into short cues, the can a little further along the piece's
    strokes in each: or staying where it is, if no paint is added in this stretch."""
    done_before = moment.before["paint"]
    done_after = moment.after["paint"] if grows else done_before
    reached_by_arm = {key: start + ARM_ACTS_AT * ARM_SECONDS for beat, key in SPRAYS_THROUGH.items()
                      if beat == moment.robot_beat}
    count = max(1, math.ceil((end - start) * CUES_A_SECOND_OF_SPRAYING))
    cues, stands = [], {**was, **spraying_at(done_before)}
    for number in range(1, count + 1):
        then = {**now, **spraying_at(done_before + number / count * (done_after - done_before))}
        cues.append({"name": "sprays", "start": start + (number - 1) / count * (end - start),
                     "end": start + number / count * (end - start), "from": stands, "to": then, **reached_by_arm})
        stands = then
    return cues
