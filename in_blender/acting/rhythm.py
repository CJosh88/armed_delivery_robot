"""
The rhythm of a beating.

The director (src/director.py) gives every blow at the worker one second,
landing 0.4 s into it: a metronome, and every blow the same. Nobody hits like
that. Here each run of such blows, one cue after another with nothing else in
between, is given a rhythm of its own: which kind each blow is (blows.py), and
when it lands. A blow stays within its own cue, so there is still one for every
action of the robot and none while the robot's arm is busy; the first of a run
lands where the director put it, because what he did before leads up to that
moment; and after the last he has time to be back in his stance as the next
cue begins. In between, the gaps run from two quick blows to a pause.

It is drawn from the cues alone, so the replay of a session always comes out
the same. The worker's cues follow: he flinches at a blow when it comes.
"""

from random import Random

BLOW = "strikes_person"
# Seconds each kind of blow takes: from his first move into it until it lands, and from then until he is over it.
LEADS_UP = {"quick": 0.45, "full": 0.5, "heavy": 0.55}
GOT_OVER = {"quick": 0.6, "full": 0.68, "heavy": 0.75}
STARTS_NEXT_AFTER = 0.28        # seconds after a blow lands, at the soonest, that he starts into the next
FIRST_KIND = "quick"            # a run opens with what there is time for
HOW_OFTEN = {"full": 0.5, "quick": 0.3, "heavy": 0.2}
ROOM_FOR = ("full", FIRST_KIND)         # what he strikes instead when there is no time for the kind that was drawn
NOT_TWICE_RUNNING = "heavy"
LANDS_NO_SOONER, LANDS_NO_LATER = 0.25, 0.3     # seconds a blow keeps from the start and from the end of its cue
EARLY, LATE = 0.35, 0.35         # how often a blow comes as soon as it can, and as late as it can


def with_rhythm(shot: dict) -> dict:
    """The shot with every run of blows at the worker given its rhythm: each blow's cue with its
    "blow" (the kind) and its mark where the blow now lands, the worker's cues moved by as much."""
    attacker = [dict(cue) for cue in shot["attacker"]]
    moved = {}                  # where a blow was to land -> where it lands now
    for run in runs_of(attacker):
        for cue, kind, lands in zip(run, *rhythm_of(run)):
            moved[cue["mark"]] = lands
            cue.update(blow=kind, mark=lands)
    return {**shot, "attacker": attacker, "victim": [following(cue, moved) for cue in shot["victim"]]}


def runs_of(cues: list[dict]) -> list[list[dict]]:
    """The runs of blows at the worker: cues that follow one another with no other cue in between."""
    runs = [[]]
    for cue in cues:
        if cue["name"] == BLOW:
            runs[-1].append(cue)
        elif runs[-1]:
            runs.append([])
    return [run for run in runs if run]


def rhythm_of(run: list[dict]) -> tuple[list[str], list[float]]:
    """The kind of each blow of a run and the moment it lands."""
    chance = Random(round(run[0]["mark"] * 1000) + len(run))
    kinds, lands = [FIRST_KIND], [run[0]["mark"]]
    for number, cue in enumerate(run[1:], start=1):
        is_last = number == len(run) - 1
        drawn = next_kind(chance, kinds[-1])
        kind = next((kind for kind in (drawn, *ROOM_FOR) if has_room(window(cue, kind, lands[-1], is_last))), FIRST_KIND)
        soonest, latest = window(cue, kind, lands[-1], is_last)
        kinds.append(kind)
        lands.append(soonest + max(latest - soonest, 0.0) * how_late(chance))
    return kinds, lands


def next_kind(chance: Random, before: str) -> str:
    kinds = [kind for kind in HOW_OFTEN if not (kind == before == NOT_TWICE_RUNNING)]
    return chance.choices(kinds, [HOW_OFTEN[kind] for kind in kinds])[0]


def window(cue: dict, kind: str, landed_before: float, is_last: bool) -> tuple[float, float]:
    """The soonest and the latest a blow of a kind may land within its cue, after the one before it."""
    soonest = max(cue["start"] + LANDS_NO_SOONER, landed_before + STARTS_NEXT_AFTER + LEADS_UP[kind])
    return soonest, cue["end"] - (GOT_OVER[kind] if is_last else LANDS_NO_LATER)


def has_room(window: tuple[float, float]) -> bool:
    return window[0] <= window[1]


def how_late(chance: Random) -> float:
    """Where in its window a blow lands, from 0 (as soon as it can) to 1: often at one end or the
    other, which is what makes two quick blows, and a pause."""
    drawn = chance.random()
    if drawn < EARLY:
        return 0.15 * chance.random()
    if drawn > 1.0 - LATE:
        return 1.0 - 0.15 * chance.random()
    return chance.random()


def following(cue: dict, moved: dict) -> dict:
    """A cue of the worker's that hangs on a blow (he flinches at it, or passes out under it), moved with the blow."""
    later = moved.get(cue["mark"], cue["mark"]) - cue["mark"]
    return {**cue, **{key: cue[key] + later for key in ("start", "end", "mark")}}
