"""
What is done with a cue that has no acting of its own yet: the pose-to-pose
movement that People.play makes of it, from the cue's "from" pose to its "to"
pose, with a blow down at its mark if it is a blow. So no replay fails for a
movement that nobody has acted out.
"""

from in_blender.acting import leaving, stepping
from in_blender.motion.pose import eased, mix

BLOWS = ("strikes", "swings", "breaks_free", "shoves")
JOINS_OVER = 6                  # frames


def pose_to_pose(actor, cue: dict, following: dict | None) -> None:
    if "path" in cue:
        leaving.leaves(actor, cue, following)
        return
    take = actor.take
    take.play(stepping.carrying_on(take), cue["start"], **take.doing[-1])      # he goes on as he was: held, he would freeze
    stops = [(cue["start"], actor.still(cue["from"])), (cue["end"], actor.still(cue["to"]))]
    if cue["name"].startswith(BLOWS):
        stops.insert(1, (cue["mark"], actor.still({**cue["to"], "pose": "bat_on_person"})))
    take.play(lambda seconds: between(stops, seconds), cue["end"], JOINS_OVER, both_hands=False, looks_at=None)


def between(stops: list, seconds: float):
    """The pose at a moment between timed poses, easing out of each and into the next."""
    for (start, before), (end, after) in zip(stops, stops[1:]):
        if seconds <= end and end > start:
            return mix(before, after, eased(min(1.0, max(0.0, (seconds - start) / (end - start)))))
    return stops[-1][1]
