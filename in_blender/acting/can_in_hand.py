"""
The spray can through a replay: in his left fist from the first frame, its
body the colour of the paint each cue has in it, and on the floor from the
moment a cue has him drop it. Someone who leaves with it takes it along.
"""

import math

from in_blender.acting.attacker import LET_GO_AT_MARK
from in_blender.motion import grip, keying
from in_blender.motion.pose import Pose

HAND = "L"
SECONDS_TO_FALL = 0.4           # a can let go of is on the floor this much later


def carried(actor, people, poses: list[Pose], clips: list[dict], clock) -> list[Pose]:
    """Keys the can for the whole shot and returns his poses with the fist closed round it for as
    long as he holds it. They are the poses his body is then keyed with, so nothing is changed if
    he holds no can as the shot starts."""
    if clips[0]["from"].get("holds") != "can":
        return poses
    character, can = actor.character, people.the_can()
    dropped = next((cue for cue in clips if cue.get("drops", {}).get("what") == "can"), None)
    let_go_at = (dropped["mark"] if dropped["name"] in LET_GO_AT_MARK else dropped["end"]) if dropped else math.inf
    fist = grip.closed_hand(actor.skeleton, HAND)
    poses = [pose.with_rotations(fist) if frame / clock.fps < let_go_at else pose for frame, pose in enumerate(poses)]
    character.hold(can.object, HAND, frame=1)
    for cue in clips:
        for person, seconds in ((cue["from"], cue["start"]), (cue["to"], cue["end"])):
            if person and "can_paint" in person:
                can.show_paint(person["can_paint"], clock.frame_at(seconds))
    if dropped:
        # The hand has to be where it is at that moment for the can to be let go from there.
        character.place([0.0, 0.0], 0.0)
        keying.apply(character.armature, actor.skeleton, poses[round(let_go_at * clock.fps)])
        character.hold(None, HAND, frame=clock.frame_at(let_go_at))
        people.lay_can(dropped["drops"]["position"], clock.frame_at(let_go_at + SECONDS_TO_FALL))
    return poses
