"""
The protest scenario as plain data for the renderer: what its layout says of
the protester's sign and paint, and at each moment where he is, how he stands
and whether the sign is still in his hands.

He is played by the cast's "attacker", and his sign is to the renderer the
attacker's bat with a board on it (in_blender/people/placard.py). So his entry
names the bat and the brawl's poses, and a replay moves him with the brawl's
recorded movement. "protesting" is the one pose of his own.
"""

from fight import DOWN, HELD, RETURNING, next_to

from protest_world import GREEN_PAINT, SLOGAN, ProtestWorld
from protester import PROTESTING
from scene_layout import position_of, yaw_towards

POSES = {PROTESTING: "protesting", RETURNING: "walking", HELD: "held", DOWN: "knocked_down"}


def layout_entry(world: ProtestWorld) -> dict:
    entry = {"slogan": SLOGAN, "paint": list(GREEN_PAINT)}
    if world.entrance_sign:
        entry["entrance_sign"] = world.entrance_sign
    return entry


def people(world: ProtestWorld, shot_wound: dict) -> list[dict]:
    fight = world.fight
    return [{"role": "attacker", "position": position_of(fight.attacker_cell),
             "yaw_degrees": yaw_towards(fight.attacker_cell, fight.facing(world)), "pose": pose_of(world),
             "holds": "bat" if fight.has_bat else None, **shot_wound}]


def pose_of(world: ProtestWorld) -> str:
    fight = world.fight
    if fight.stance in POSES:
        return POSES[fight.stance]
    # Turned on the robot. With it in reach, the sign is up in one picture and down on it in the next.
    lands = next_to(fight.attacker_cell, world.cell) and not fight.bat_up
    return "bat_at_robot" if lands else "bat_raised"
