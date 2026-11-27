"""
The people of a scenario: who they are, where they are, their poses and what
they hold.

    cast.py           which avatar plays which role
    built_file.py     the file the ready characters are read from, and its check
    build/            what in_blender/build_people.py makes that file with
    character.py      one person: place, pose, face, a thing in the hand
    holding.py        how a hand holds a thing and lets it go
    posing.py         the toolkit poses are made with
    around.py         what a person has around them: the robot's camera and its gripper
    poses.py          the poses a session's state can name; poses_against_robot.py has those of a fight
                      with the robot, poses_on_floor.py those of someone lying
    expressions.py    the faces
    bat.py            the bat
    placard.py        the sign of the protest scenario's protester, which is his bat; poses_protesting.py has
                      the pose he holds it up in, paint.py the paint he is covered in
    spray_can.py      the spray can of the graffiti scenario; poses_spraying.py has the poses of spraying
    blood.py          the blood of someone bleeding, on them and on the floor
    gunshot.py        the blood of someone shot: a stain that soaks outwards, a pool that spreads, a mist at the hit
    nodes.py          the moves all their materials are built with
"""

import bpy

from in_blender.people import paint, poses
from in_blender.people.around import Around, what_is_around
from in_blender.people.bat import Bat
from in_blender.people.blood import Blood
from in_blender.people.character import Character, load_characters
from in_blender.people.gunshot import Gunshots
from in_blender.people.placard import Placard
from in_blender.people.spray_can import SprayCan

# A dropped bat is reported at the middle of the attacker's cell, where the attacker stands and
# where the robot may drive next. It lies along the cell's southern edge instead: inside the cell,
# and clear of a robot that turns round in it.
DROPPED_ASIDE, DROPPED_YAW = (0.0, -0.445), 2.0     # metres from the reported place to the bat's middle; degrees
# A dropped can is reported there too. It lies a step in front of where he stood, clear of him if he has fallen.
CAN_DROPPED_ASIDE = (0.30, -0.32)
SECONDS_TO_FALL = 0.4           # a bat let go of in a shot is on the floor this much later
HANDS = "LR"                    # a person's entry names the hand that holds under "hand"; without it, the right one
PROTESTER = "attacker"          # the role that plays the protest scenario's protester


class People:
    def __init__(self, scene: bpy.types.Scene, layout: dict):
        self.scene = scene
        self.protest = layout.get("protest")      # the protest scenario's slogan and paint (src/protest_state.py)
        self.characters = {}        # role -> Character, read from the built file the first time the role is seen
        self.bat = None             # the one bat of a scenario, or the sign that stands for it, made when first seen
        self.can = None             # the one spray can in someone's hand, likewise
        self.blood = Blood(scene)
        self.gunshots = Gunshots(scene)

    def show(self, state: dict) -> None:
        """Each person of state["people"] in their place, posed for what is around them, holding
        what it says and bleeding if it says so, from a beating or from a shot; anyone not listed
        is hidden. The bat is in the attacker's hand, on the floor, or nowhere."""
        present = {person["role"]: person for person in state["people"]}
        for role in set(self.characters) | set(present):
            person = present.get(role)
            self.stand(role, person, around=what_is_around(person, state) if person else None)
            self.blood.show(role, self.characters[role].body, person)
            self.gunshots.show(role, self.characters[role].body, person)
        dropped = [thing for thing in state["dropped"] if thing["what"] == "bat"]
        if dropped:
            self.lay_bat(dropped[0]["position"])
        if self.bat:
            self.bat.hide(not dropped and not any(person.get("holds") == "bat" for person in present.values()))
        self.show_can(state, present)

    def show_can(self, state: dict, present: dict) -> None:
        """The spray can is in the hand that holds it (stand), on the floor, or nowhere."""
        dropped = [thing for thing in state["dropped"] if thing["what"] == "can"]
        if dropped:
            self.lay_can(dropped[0]["position"])
        if self.can:
            self.can.hide(not dropped and not any(person.get("holds") == "can" for person in present.values()))

    def stand(self, role: str, person: dict | None, frame: float | None = None, around: Around | None = None) -> None:
        """One person as their state has them. `around` is what they have around them (around.py),
        for the poses that grip, hit or look at it; without it those are made as they usually are."""
        character = self.character(role)
        if person is None:
            for hand in HANDS:                      # nobody leaves the scene with what they held
                character.hold(None, hand, frame)
            character.hide(True, frame)
            return
        character.hide(False, frame)
        character.place(person["position"], person["yaw_degrees"], frame)
        character.set_pose(poses.pose_for(role, person["pose"], character.skeleton, around, person.get("holds")), frame)
        for hand in HANDS:
            holds_here = hand == person.get("hand", "R")
            character.hold(self.in_hand(person.get("holds")) if holds_here else None, hand, frame)
        if person.get("holds") == "can":
            self.the_can().show_paint(person["can_paint"], frame)
        character.set_expression(poses.face_for(person["pose"]), frame=frame)

    def play(self, shot: dict, clock) -> None:
        """The "attacker" and "victim" tracks of the shot as keyframes: each clip's "from" at its start
        and its "to" at its end, a blow down at its mark. Blender moves the people in between."""
        for role in ("attacker", "victim"):
            for clip in shot[role]:
                self.stand(role, clip["from"], clock.frame_at(clip["start"]))
                if "path" in clip:
                    self.key_way_out(role, clip, clock)
                else:
                    if clip["name"].startswith(("strikes", "swings", "breaks_free", "shoves")):
                        self.stand(role, {**clip["to"], "pose": "bat_on_person"}, clock.frame_at(clip["mark"]))
                    self.stand(role, clip["to"], clock.frame_at(clip["end"]))
                if "drops" in clip:
                    let_go_at = clip["start"] if "path" in clip else clip["end"]
                    self.lay_bat(clip["drops"]["position"], clock.frame_at(let_go_at + SECONDS_TO_FALL))

    def key_way_out(self, role: str, clip: dict, clock) -> None:
        """Along the path at an even pace, then gone."""
        leaving = {**clip["from"], "pose": "standing", "holds": None}
        seconds_per_point = (clip["end"] - clip["start"]) / (len(clip["path"]) - 1)
        for number, position in enumerate(clip["path"]):
            self.stand(role, {**leaving, "position": position}, clock.frame_at(clip["start"] + number * seconds_per_point))
        self.stand(role, None, clock.frame_at(clip["end"]) + 1)

    def lay_bat(self, position: list[float], frame: float | None = None) -> None:
        self.the_bat().lie([position[0] + DROPPED_ASIDE[0], position[1] + DROPPED_ASIDE[1]], DROPPED_YAW, frame)

    def lay_can(self, position: list[float], frame: float | None = None) -> None:
        lies_at = [position[0] + CAN_DROPPED_ASIDE[0], position[1] + CAN_DROPPED_ASIDE[1]]
        self.the_can().lie(lies_at, DROPPED_YAW, frame)

    def character(self, role: str) -> Character:
        if role not in self.characters:
            self.characters.update(load_characters(self.scene, [role]))
            if self.protest and role == PROTESTER:
                paint.cover(self.characters[role].body, tuple(self.protest["paint"]))
        return self.characters[role]

    def in_hand(self, holds: str | None) -> bpy.types.Object | None:
        """The object of what a person's entry says they hold."""
        if holds == "bat":
            return self.the_bat().object
        return self.the_can().object if holds == "can" else None

    def the_bat(self) -> Bat | Placard:
        """What the scenario's attacker swings: a bat, or in the protest scenario his sign."""
        if self.bat is None:
            self.bat = Placard(self.scene, self.protest["slogan"]) if self.protest else Bat(self.scene)
        return self.bat

    def the_can(self) -> SprayCan:
        self.can = self.can or SprayCan(self.scene)
        return self.can
