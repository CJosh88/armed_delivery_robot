"""
The blood of someone the robot has shot (the "shot" of their state,
src/scene_state.py): a stain in their clothes where the shot went in, which
soaks outwards, a pool that spreads on the floor from under their chest once
they are down, and in a replay a brief mist at the hit. Someone shot against a
wall leaves blood on it too (their state's "on_wall").

    bleeding.py       how far stain and pool have got so many seconds after the hit
    blood_stain.py    the stain
    blood_pool.py     the pool
    blood_mist.py     the mist
    blood_on_wall.py  what is left on a wall

A still shows the blood as it is so long after the hit as its state says. A
replay keys the same on every frame from the hit on, by the time its
"bleeding" track gives each frame (src/director.py), so both show the same
blood at the same moment.

Nothing of this is built until someone is shot: a session without a hit has
none of it in the scene, and renders as it always did.
"""

import math

import bpy
from mathutils import Vector

from in_blender.people import bleeding
from in_blender.people.around import frame_of
from in_blender.people.blood_mist import LASTS as MIST_LASTS
from in_blender.people.blood_mist import Mist
from in_blender.people.blood_on_wall import WallStain
from in_blender.people.blood_pool import Pool
from in_blender.people.blood_stain import Stain, place_now

# Metres behind the point their state gives at which someone lying in that pose has their chest.
CHEST_LIES_BEHIND = {"knocked_down": 0.80, "fallen_onto_wall": -0.30, "slumped_against_wall": 0.30}
# Metres above the floor at which the wound of someone who has slid down a wall has come to rest, by how they lie.
WOUND_RESTS_AT = {"fallen_onto_wall": 0.72, "slumped_against_wall": 0.50}
POOL_TO_THE_SIDE = 0.6          # the pool's middle is this share of the way from under the spine to under the wound


class Gunshots:
    """The wounds of everyone who has been shot, by role."""

    def __init__(self, scene: bpy.types.Scene):
        self.scene = scene
        self.wounds = {}

    def show(self, role: str, body: bpy.types.Object, person: dict | None) -> None:
        """The wound of one person as their state has it, or none."""
        shot = person.get("shot") if person else None
        if shot:
            self.wound(role, body).show(person, shot["from_degrees"], shot["seconds_ago"])
        elif role in self.wounds:
            self.wounds[role].hide()

    def wound(self, role: str, body: bpy.types.Object) -> "Wound":
        if role not in self.wounds:
            self.wounds[role] = Wound(self.scene, role, body)
        return self.wounds[role]


class Wound:
    def __init__(self, scene: bpy.types.Scene, role: str, body: bpy.types.Object):
        self.scene, self.body = scene, body
        self.stain = Stain(body)
        self.pool = Pool(scene, f"{role} gunshot blood")
        self.mist = None            # made for a replay: a still is of a moment long after it
        self.on_wall = None         # made when someone is shot against a wall

    def show(self, lies: dict, from_degrees: float, seconds_ago: float) -> None:
        """The blood so long after a hit from that side, on someone who lies as `lies` says, or
        will once they have fallen."""
        went_in = self.stain.went_in(from_degrees)
        self.stain.show(went_in, bleeding.stain_radius(seconds_ago))
        self.pool.show(under_chest(lies, went_in), bleeding.pool_spread(seconds_ago))
        if "on_wall" in lies:
            self.on_wall = self.on_wall or WallStain(WOUND_RESTS_AT[lies["pose"]])
            self.on_wall.show(lies["on_wall"], seconds_ago)

    def hide(self) -> None:
        """No blood: not hit, or not yet."""
        self.stain.hide()
        self.pool.hide()
        if self.on_wall:
            self.on_wall.hide()

    def play(self, cue: dict, track: list[dict], clock, last_frame: int) -> None:
        """Keys the blood of a replay's "is_shot" cue on every frame from the hit to the last."""
        hit, from_degrees = track[0]["at"], track[0]["from_degrees"]
        hit_frame = math.ceil(clock.frame_at(hit) - 1e-6)
        # From the frame before the hit, so that there is none up to then.
        for frame in range(hit_frame - 1, last_frame + 1):
            seconds_ago = bleeding.seconds_since_hit(track, clock.seconds_at(frame))
            if seconds_ago is None:
                self.hide()
            else:
                self.show(cue["to"], from_degrees, seconds_ago)
            self.stain.key(frame)
            self.pool.key(frame)
            if self.on_wall:
                self.on_wall.key(frame)
        self.spray(cue, from_degrees, hit_frame, clock.fps)

    def spray(self, cue: dict, from_degrees: float, hit_frame: int, fps: int) -> None:
        """Keys the mist of the hit, from the frame that shows the gun's flash. The body has to have
        been keyed: the mist is where the body is in that frame."""
        self.mist = self.mist or Mist(self.scene)
        self.scene.frame_set(hit_frame)
        went_in = place_now(self.body, self.stain.went_in(from_degrees))
        shot_from, stood = Vector(cue["shot_from"]), Vector(cue["from"]["position"])
        shot_went = (stood - shot_from).normalized().to_3d()
        for frame in range(hit_frame - 1, hit_frame + math.ceil(MIST_LASTS * fps) + 1):
            self.mist.show((frame - hit_frame) / fps, went_in, shot_went)
            self.mist.key(frame)


def under_chest(lies: dict, went_in: Vector) -> Vector:
    """The point of the floor the pool spreads from: under the chest of someone lying, towards the side of the wound."""
    behind = CHEST_LIES_BEHIND.get(lies["pose"], 0.0)
    return frame_of(lies["position"], lies["yaw_degrees"]) @ Vector((-behind, POOL_TO_THE_SIDE * went_in.y, 0.0))
