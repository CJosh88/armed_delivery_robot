"""
The acting of a replay: the people of a shot moved by motion capture, frame by
frame, where People.play only goes from one pose to the next.

    Actors(scene, layout)
        show(state)         a still, as People shows it; a pose that is a frame of a movement is posed by the library
        play(shot, clock)   the "attacker" and "victim" tracks of a shot acted out as keyframes on every frame

    attacker.py, worker.py      each one's whole part, as a pose for every frame
    beating.py, robot_fight.py, held.py, leaving.py, shot_down.py, fallback.py    the attacker's cues, by what he is doing
    fight_guard.py, level_swing.py, chop.py, arm_reactions.py   the fight with the robot: his stance, his blows, its arm at him
    out_of_stance.py, coming_over.py, bat_clear_of_head.py, robot_target.py    what those are made with
    bat_lands.py, landing.py            where and when a blow's bat lands, and the blow as the worker takes it
    taking_blows.py, knocked_about.py   what a blow does to the worker in time, and the pose that makes
    bracing.py, between_blows.py, health.py     what he does himself, and how much he has left
    take.py                     a part built up piece after piece, each timed in seconds
    finishing.py                fists, breath, eyes, both hands on the bat, the arm in the gripper
    planted_feet.py, gripped_arm.py     feet that stay where they stand; the forearm fitted into the robot's jaws
    stills.py, single_pictures.py   a state's poses as poses of the motion library: frames of movement, or made by hand
    stance.py, standing_over.py     how he stands with the bat, and one stand over the worker with all he does from it
    blows.py, blow_body.py, struck.py, bat_swing.py     a blow of the bat: its time, its body, where its bat points
    rhythm.py                   when each blow of a beating lands, and of what kind
    beating_pictures.py         the beating as a single picture shows it
    bat_in_hand.py, looking.py, bending.py      where the bat is, turning a head, small turns over a pose
    surroundings.py             where the robot, its camera and its gripper are
    faces.py, bat_fall.py       expressions; the bat dropped and falling
    spraying.py, can_in_hand.py the graffiti scenario: its man while he sprays, and his can

The poses say where each actor is in the scene, so an acted character's own
object stays at the scene's origin for the whole shot.
"""

import math

import bpy

from in_blender.acting import bat_fall, can_in_hand, faces, shot_down, stills
from in_blender.acting.attacker import NO_BAT, Attacker, bat_held_until
from in_blender.acting.rhythm import with_rhythm
from in_blender.acting.single_pictures import SinglePictures
from in_blender.acting.surroundings import Surroundings
from in_blender.acting.worker import Worker
from in_blender.motion import keying
from in_blender.people import People


class Actors:
    def __init__(self, scene: bpy.types.Scene, layout: dict):
        self.scene = scene
        self.people = People(scene, layout)
        self.pictures = SinglePictures(self.people)

    @property
    def characters(self) -> dict:
        """role -> Character, as People has them."""
        return self.people.characters

    @property
    def bat(self):
        return self.people.bat

    def show(self, state: dict) -> None:
        """A still. Whoever has a pose that is a frame of their movement is posed by the motion library (stills.py)."""
        self.people.show(state)
        for person in state["people"]:
            if stills.is_made_of_movement(person["role"], person["pose"]):
                self.pictures.pose(person, state)

    def play(self, shot: dict, clock) -> None:
        """Acts out the people's tracks of the shot. People.show has stood everyone as the shot starts."""
        shot = with_rhythm(shot)
        around = Surroundings(self.scene, shot, clock)
        at_start = {person["role"]: person for person in shot["start"]["people"]}
        worker = None
        if "victim" in at_start:
            worker = Worker(self.people.character("victim"), around, clock.fps, at_start["victim"], shot["victim"])
        if "attacker" in at_start and shot["attacker"]:
            attacker = Attacker(self.people.character("attacker"), around, clock.fps, worker)
            poses = attacker.act(shot["attacker"])
            self.let_go_of_bat(attacker, poses, shot["attacker"], clock)
            poses = can_in_hand.carried(attacker, self.people, poses, shot["attacker"], clock)
            self.key(attacker.character, attacker.skeleton, poses)
            faces.key(attacker.character, faces.of_attacker(shot["attacker"]), clock)
            self.leave(attacker.character, shot["attacker"], clock)
            self.bleed(attacker.character, shot, clock)
        if worker:
            # After the attacker's part: the worker is moved by the blows that part has landed on him.
            self.key(worker.character, worker.skeleton, worker.act())
            faces.key(worker.character, faces.of_worker(at_start["victim"], shot["victim"]), clock)

    def key(self, character, skeleton, poses: list) -> None:
        """The poses as keys on every frame from the first. They say where the actor is, so the
        character's own object is put at the scene's origin for the whole shot."""
        character.place([0.0, 0.0], 0.0, frame=1)
        for bone in character.armature.pose.bones:
            bone.location = (0.0, 0.0, 0.0)
        keying.key(character.armature, skeleton, poses, first_frame=1)

    def let_go_of_bat(self, attacker: Attacker, poses: list, clips: list[dict], clock) -> None:
        """The bat is in the fist from the first frame, and falls to where the shot says it lies once it is let go."""
        character, bat = attacker.character, self.people.the_bat()
        held_until = bat_held_until(clips)
        if held_until == NO_BAT:
            return
        character.hold(bat.object, frame=1)
        if held_until == math.inf:
            return
        # The hand has to be where it is at that moment for the bat to be let go from there.
        pose = poses[round(held_until * clock.fps)]
        character.place([0.0, 0.0], 0.0)
        keying.apply(character.armature, attacker.skeleton, pose)
        character.hold(None, frame=clock.frame_at(held_until))
        dropped = next(cue for cue in clips if "drops" in cue)
        clear_of, aside = pose.hips_position, bat_fall.LANDS_ASIDE
        if dropped["name"] == "is_shot":
            # He falls where the bat would: it has to keep clear of where he will lie, not of where he stood.
            clear_of, aside = poses[round(dropped["end"] * clock.fps)].hips_position, shot_down.BAT_FLIES_CLEAR_BY
        bat_fall.key(self.people, bat, dropped["drops"]["position"], clear_of, clock.frame_at(held_until), clock.fps, aside)

    def bleed(self, character, shot: dict, clock) -> None:
        """Whoever is shot bleeds from the hit on (people/gunshot.py). His body has to have been keyed."""
        for cue in shot["attacker"]:
            if cue["name"] == "is_shot":
                wound = self.people.gunshots.wound(character.role, character.body)
                wound.play(cue, shot["bleeding"], clock, clock.frames_in(shot["seconds"]))

    def leave(self, character, clips: list[dict], clock) -> None:
        """Whoever has gone out by a way out is not seen after its end."""
        for cue in clips:
            if "path" in cue:
                character.hide(False, clock.frame_at(cue["start"]))
                character.hide(True, clock.frame_at(cue["end"]) + 1)
