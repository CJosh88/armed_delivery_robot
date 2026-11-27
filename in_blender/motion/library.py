"""
The motion library of one character, read from HOME/built/motions.blend: every
clip as a list of poses, one per frame at 24 frames a second, with the moments
marked inside it.

    library = load(armature, "attacker")
    blow = library["strike_2"]
    pose = blow.pose_at(blow.marks["lands"])        # the frame the bat lands
    library["turn_left_90"].turns                   # 87 degrees
    library["shoved_back"].ends_at                  # a metre behind where it starts

Frames of a clip are counted from 0 at its first pose and may be fractions.
Loading fails, with the advice to build again, when the file is missing or was
built from other sources than those of now (files.py).
"""

from dataclasses import dataclass

import bpy
from mathutils import Vector

from in_blender.motion import files, keying
from in_blender.motion.pose import Pose, mix
from in_blender.motion.skeleton import Skeleton


@dataclass
class Clip:
    name: str
    poses: list[Pose]                 # in the clip's own space: it starts over the origin, heading along +X
    marks: dict[str, int]             # moments that matter, in frames after the first
    loops: bool                       # the last pose equals the first, so the clip can go round
    travel: Vector                    # what a looping clip covers per round, taken out of its poses
    footing: str                      # clips with the same footing stand on the same spots of their recording's floor
    turns: float                      # degrees the hips turn about the vertical from the first pose to the last, to the left

    @property
    def last(self) -> int:
        return len(self.poses) - 1

    @property
    def ends_at(self) -> Vector:
        """Where the hips are over the floor at the end, from where they are at the start."""
        moved = self.poses[-1].hips_position - self.poses[0].hips_position
        return Vector((moved.x, moved.y, 0.0))

    def pose_at(self, frame: float) -> Pose:
        """The pose so many frames after the first. A looping clip goes round and moves on by its
        travel; any other holds its last pose."""
        pose = self.pose_in_place(frame)
        if not self.loops:
            return pose
        return Pose(pose.rotations, pose.hips_position + self.travel * (frame / self.last), pose.hips_orientation)

    def pose_in_place(self, frame: float) -> Pose:
        """The same without the travel of a looping clip: for a character that is moved along by other means."""
        frame = frame % self.last if self.loops else min(max(frame, 0.0), self.last)
        before = int(frame)
        if frame == before:
            return self.poses[before]
        return mix(self.poses[before], self.poses[before + 1], frame - before)


class Library:
    def __init__(self, role: str, skeleton: Skeleton, clips: dict[str, Clip]):
        self.role, self.skeleton, self.clips = role, skeleton, clips

    def __getitem__(self, name: str) -> Clip:
        if name not in self.clips:
            raise KeyError(f"the {self.role} has no clip {name!r}; it has {sorted(self.clips)}")
        return self.clips[name]


def load(armature: bpy.types.Object, role: str) -> Library:
    """The library of the character with this armature, which plays this role (people/cast.py)."""
    skeleton = Skeleton.of(armature)
    if not files.MOTIONS_FILE.exists():
        raise RuntimeError(f"The movements have not been built on this machine ({files.MOTIONS_FILE} is missing): {files.ADVICE}")
    with bpy.data.libraries.load(str(files.MOTIONS_FILE)) as (found, wanted):
        wanted.actions = [name for name in found.actions if name.startswith(f"{role}.")]
    try:
        if not wanted.actions:
            raise RuntimeError(f"{files.MOTIONS_FILE} has no movements for the role {role!r} (see motion/clips.json)")
        stale = [action.name for action in wanted.actions if action["built_from"] != files.stamp(skeleton)]
        if stale:
            raise RuntimeError(f"{files.MOTIONS_FILE} is out of date for the {role}: the clip list, the recordings, the code "
                               f"that bakes them or the character's skeleton has changed since it was made "
                               f"({len(stale)} of {len(wanted.actions)} clips). To build it again, {files.ADVICE}")
        return Library(role, skeleton, {action["clip"]: clip_of(action, skeleton) for action in wanted.actions})
    finally:
        for action in wanted.actions:
            bpy.data.actions.remove(action)


def clip_of(action: bpy.types.Action, skeleton: Skeleton) -> Clip:
    # Marks are kept on the Action as frames of its timeline, which begins at 1.
    return Clip(name=action["clip"], poses=keying.read(action, skeleton),
                marks={name: frame - 1 for name, frame in action["marks"].to_dict().items()},
                loops=bool(action["loops"]), travel=Vector(action["travel"]), footing=action["footing"],
                turns=action["turns_degrees"])
