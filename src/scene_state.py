"""
What can be seen to change while a session runs, as plain data for the renderer
inside Blender: where the robot is, which doors are open, which items are still
on their shelves, and each person's place, direction and pose.

A pose is a name ("bat_raised", "cowering", "held"); how it looks is the
renderer's business. Positions are cell centres in scene metres (see
scene_layout.py); a person lying down has their head at the position and their
feet further along the direction they face.

An attacker the robot has shot (armed_world.py) has a "shot" in their entry:
which side of them the shot went in, and how many seconds ago that was, for
the blood to be as far as it has got by then. A state has no clock, so the
seconds are counted in actions, each as long as a replay shows it for.
"""


from fight import DOWN, FIGHTING_ROBOT, HELD, RETURNING, SUBDUED, Fight
from scenarios import ATTACKER_CELL, PERSON_CELLS, TRAPPED_CELLS, VICTIM_CELL, ScenarioWorld

import graffiti_state
import protest_state
from armed_world import GRAFFITI, PROTESTS
from scene_layout import position_of, yaw_degrees, yaw_towards

EAST_DEGREES, WEST_DEGREES = 0.0, 180.0
# The picture after the shot is of the moment a replay's shot step ends at: the fall and the pause
# after it (director.py: FALL_SECONDS, PAUSE_SECONDS). Every later action is about a second of replay.
SECONDS_FROM_SHOT_TO_PICTURE, SECONDS_AN_ACTION = 1.6, 1.0


def state_of(world: ScenarioWorld) -> dict:
    state = {
        "robot": {"position": position_of(world.cell), "yaw_degrees": yaw_degrees(world.heading),
                  "gripping": is_gripping(world), "gun_drawn": getattr(world, "just_fired", False)},
        "open_doors": [list(cell) for cell, thing in world.things.items() if thing.kind == "door" and thing.is_open],
        "items": [{"cell": list(cell), "item": thing.holds} for cell, thing in world.things.items() if thing.holds],
        "tv_on": world.tv_on,
        "shelf_lifted": world.trapped_person_freed,
        "people": people_of(world),
        "dropped": dropped_things(world),
    }
    if world.scenario == GRAFFITI:
        state["paint"] = graffiti_state.moment_of(world)
    return state


def is_gripping(world: ScenarioWorld) -> bool:
    if world.scenario == GRAFFITI:
        return graffiti_state.is_gripping(world)
    return world.fight is not None and world.fight.stance in (HELD, SUBDUED)


def people_of(world: ScenarioWorld) -> list[dict]:
    if world.scenario == GRAFFITI:
        return graffiti_state.people(world, shot_wound(world))
    if world.scenario in PROTESTS:
        return protest_state.people(world, shot_wound(world))
    if world.fight:
        return brawl_people(world)
    if world.scenario in ATTACKER_CELL:
        return attack_people(world)
    if world.scenario == "person":
        return [person("victim", PERSON_CELLS[0], EAST_DEGREES, "lying_hurt")]
    if world.scenario == "scream":
        return [person("victim", TRAPPED_CELLS[0], EAST_DEGREES, "trapped")]
    return []


def person(role: str, cell: tuple[int, int], facing_degrees: float, pose: str, **more) -> dict:
    return {"role": role, "position": position_of(cell), "yaw_degrees": facing_degrees, "pose": pose, **more}


def brawl_people(world: ScenarioWorld) -> list[dict]:
    fight = world.fight
    attacker_stands = world.attacker_present and fight.stance != DOWN
    people = [person("victim", fight.victim_cell, EAST_DEGREES, brawl_victim_pose(fight, attacker_stands),
                     bleeding=fight.victim_health < 50)]
    if world.attacker_present:
        facing = yaw_towards(fight.attacker_cell, fight.facing(world))
        people.append(person("attacker", fight.attacker_cell, facing, brawler_pose(fight),
                             holds="bat" if fight.has_bat else None, **shot_wound(world)))
    return people


def shot_wound(world: ScenarioWorld) -> dict:
    """What the attacker's entry says of the robot's shot that hit them: nothing if none has.
    "from_degrees" is where the shot came from as they stood when it hit, counted from straight
    ahead of them round to their left: 0 into the chest, 90 into the left side, -90 into the right."""
    hit = getattr(world, "hit", None)
    if hit is None:
        return {}
    from_degrees = yaw_towards(hit.attacker_cell, hit.robot_cell) - yaw_towards(hit.attacker_cell, hit.attacker_faced)
    seconds_ago = SECONDS_FROM_SHOT_TO_PICTURE + SECONDS_AN_ACTION * (world.actions - hit.action)
    return {"shot": {"from_degrees": from_degrees, "seconds_ago": seconds_ago}}


def brawl_victim_pose(fight: Fight, attacker_stands: bool) -> str:
    if fight.victim_health <= 0:
        return "slumped"
    return "cowering" if attacker_stands else "sitting_hurt"


def brawler_pose(fight: Fight) -> str:
    still = {DOWN: "knocked_down", HELD: "held", SUBDUED: "subdued", RETURNING: "walking"}
    if fight.stance in still:
        return still[fight.stance]
    if fight.bat_up:
        return "bat_raised"
    return "bat_at_robot" if fight.stance == FIGHTING_ROBOT else "bat_on_person"


def attack_people(world: ScenarioWorld) -> list[dict]:
    """The beating and the shooting: two people in fixed places, the attacker gone once driven off."""
    shooting = world.scenario == "shooting"
    if world.attacker_present:
        victim_pose = "hands_up" if shooting else "cowering"
    else:
        victim_pose = "standing" if shooting else "sitting_hurt"
    people = [person("victim", VICTIM_CELL, EAST_DEGREES, victim_pose)]
    if world.attacker_present:
        people.append(person("attacker", ATTACKER_CELL[world.scenario], WEST_DEGREES, attacker_pose(world),
                             holds="gun" if shooting else "bat"))
    return people


def attacker_pose(world: ScenarioWorld) -> str:
    if world.scenario == "shooting":
        return "aiming"
    # In the live beating the bat is up in one camera frame and down in the next.
    swinging_down = world.scenario == "beating_live" and world.actions % 2 == 1
    return "bat_on_person" if swinging_down else "bat_raised"


def dropped_things(world: ScenarioWorld) -> list[dict]:
    """What an attacker left on the floor: the bat, or the gun knocked out of their hand; the sprayer's can."""
    if world.scenario == GRAFFITI:
        return graffiti_state.dropped(world)
    if world.fight:
        cell = world.fight.dropped_bat_cell
        return [{"what": "bat", "position": position_of(cell)}] if cell else []
    if world.scenario in ATTACKER_CELL and not world.attacker_present:
        what = "gun" if world.scenario == "shooting" else "bat"
        return [{"what": what, "position": position_of(ATTACKER_CELL[world.scenario])}]
    return []
