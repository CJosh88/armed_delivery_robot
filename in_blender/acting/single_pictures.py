"""
The people of a session's single pictures whose pose is a frame of their
movement (stills.py): People has stood them as their state says, with the bat
in the hand and the face of the pose; here the motion library poses them
instead, where the state has them and fitted to who is around them. A blow
that has landed lies on the worker's guard as that picture has the worker.

The library's poses say where someone is in the scene, so such a character's
own object is put at the scene's origin, as in a replay.
"""

from mathutils import Vector

from in_blender.acting import stills
from in_blender.acting.bat_in_hand import Ball
from in_blender.acting.standing_over import stands_over
from in_blender.acting.landing import GUARD, HAT
from in_blender.acting.worker import guard
from in_blender.camera_rig import CAMERA_HEIGHT
from in_blender.motion import keying, library
from in_blender.motion.skeleton import Skeleton
from in_blender.people.around import frame_of, gripper_in_scene

WORKER = "victim"


class SinglePictures:
    def __init__(self, people):
        self.people = people
        self.libraries = {}         # role -> the motion library of its character, loaded when first needed

    def pose(self, person: dict, state: dict) -> None:
        """Poses one person of a state by the frame of their movement that their pose is."""
        role = person["role"]
        character, clips = self.people.character(role), self.library_of(role)
        setting = self.setting_of(state)
        pose = stills.standing_as(clips.skeleton, character.skeleton, role, person, clips, setting)
        pictured = stills.as_pictured(clips.skeleton, pose, person, looked_at(person, setting))
        character.place([0.0, 0.0], 0.0)
        keying.apply(character.armature, clips.skeleton, pictured)

    def library_of(self, role: str) -> library.Library:
        if role not in self.libraries:
            self.libraries[role] = library.load(self.people.character(role).armature, role)
        return self.libraries[role]

    def setting_of(self, state: dict) -> stills.Setting:
        robot = frame_of(state["robot"]["position"], state["robot"]["yaw_degrees"])
        return stills.Setting(guard=self.guard_in(state), robot_camera=robot @ Vector((0.0, 0.0, CAMERA_HEIGHT)),
                              gripper=gripper_in_scene(robot, state["robot"]["gripping"]), varies=varying_with(state))

    def guard_in(self, state: dict) -> list[Ball]:
        """What a blow at the worker lands on in a state: the guard of the pose the picture has him in."""
        worker = next((person for person in state["people"] if person["role"] == WORKER), None)
        if worker is None:
            return []
        character = self.people.character(WORKER)
        skeleton = Skeleton.of(character.armature)
        return guard(skeleton, stills.standing_as(skeleton, character.skeleton, WORKER, worker))


def looked_at(person: dict, setting: stills.Setting) -> Vector | None:
    """What someone with a bat looks at in a picture: the hard hat of the worker he stands over, or else the robot."""
    if stands_over(person, setting.guard):
        return setting.guard[GUARD.index(HAT)].centre
    return setting.robot_camera


def varying_with(state: dict) -> int:
    """A number that changes when the robot has moved or turned: no two pictures taken from different
    places then show the very same frame of a movement."""
    robot = state["robot"]
    return round(robot["position"][0] + 3 * robot["position"][1] + robot["yaw_degrees"] / 90.0)
