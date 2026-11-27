"""
Reads a BVH motion-capture file and works out where every joint is, and how far
it has turned, in every frame. numpy only, so it runs inside Blender and outside.

Positions come out in metres in the frame every character of this project has:
x ahead, y to its left, z up. The file's zero pose stands at the origin facing +X.
"""

from dataclasses import dataclass, field

import numpy as np

# The CMU files are in the length unit of their ASF skeletons: inches scaled by 0.45 (mocap.cs.cmu.edu/faqs.php).
CMU_UNIT_IN_METRES = (1.0 / 0.45) * 2.54 / 100.0
# A BVH file has y up, its zero pose faces +z and has its left towards +x: (ahead, left, up) is the file's (z, x, y).
FROM_FILE_AXES = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])


@dataclass
class Joint:
    name: str
    parent: int                      # index of the parent joint, -1 for the root
    offset: np.ndarray               # from the parent, in file units
    channels: list[str] = field(default_factory=list)
    first_channel: int = 0           # where this joint's channels start in a row of the motion


@dataclass
class Motion:
    joints: list[Joint]
    frames: np.ndarray               # one row of channel values per frame
    frame_time: float

    @property
    def fps(self) -> float:
        return 1.0 / self.frame_time

    def names(self) -> list[str]:
        return [joint.name for joint in self.joints]


def read_bvh(path: str) -> Motion:
    with open(path) as file:
        tokens = file.read().split()
    motion_at = tokens.index("MOTION")
    joints, channel_count = read_skeleton(tokens[:motion_at])
    frame_count, frame_time = int(tokens[motion_at + 2]), float(tokens[motion_at + 5])
    values = np.array(tokens[motion_at + 6:motion_at + 6 + frame_count * channel_count], dtype=float)
    return Motion(joints, values.reshape(frame_count, channel_count), frame_time)


def read_skeleton(tokens: list[str]) -> tuple[list[Joint], int]:
    """The joints in the order of the file, and how many channel values one frame has."""
    joints: list[Joint] = []
    open_joints: list[int] = []      # the joints whose braces are open, outermost first
    channel_count = 0
    position = 0
    while position < len(tokens):
        token = tokens[position]
        if token in ("ROOT", "JOINT", "End"):
            # "End Site" is the tip of a bone: a joint with no channels, named after its parent.
            name = tokens[position + 1] if token != "End" else joints[open_joints[-1]].name + "_end"
            joints.append(Joint(name, open_joints[-1] if open_joints else -1, np.zeros(3)))
        elif token == "{":
            open_joints.append(len(joints) - 1)
        elif token == "}":
            open_joints.pop()
        elif token == "OFFSET":
            joints[open_joints[-1]].offset = np.array(tokens[position + 1:position + 4], dtype=float)
        elif token == "CHANNELS":
            count = int(tokens[position + 1])
            joint = joints[open_joints[-1]]
            joint.channels, joint.first_channel = tokens[position + 2:position + 2 + count], channel_count
            channel_count += count
        position += 1
    return joints, channel_count


def axis_rotation(axis: str, degrees: np.ndarray) -> np.ndarray:
    """Rotation matrices about one axis, one per frame."""
    angle = np.radians(degrees)
    cos, sin, zero, one = np.cos(angle), np.sin(angle), np.zeros_like(angle), np.ones_like(angle)
    rows = {"X": [[one, zero, zero], [zero, cos, -sin], [zero, sin, cos]],
            "Y": [[cos, zero, sin], [zero, one, zero], [-sin, zero, cos]],
            "Z": [[cos, -sin, zero], [sin, cos, zero], [zero, zero, one]]}[axis]
    return np.stack([np.stack(row, axis=-1) for row in rows], axis=-2)


def own_motion(motion: Motion, joint: Joint) -> tuple[np.ndarray, np.ndarray]:
    """A joint's rotation and place relative to its parent, per frame, in the file's axes."""
    frame_count = len(motion.frames)
    rotation = np.tile(np.eye(3), (frame_count, 1, 1))
    place = np.tile(joint.offset, (frame_count, 1))
    for number, channel in enumerate(joint.channels):
        values = motion.frames[:, joint.first_channel + number]
        if channel.endswith("position"):
            place[:, "XYZ".index(channel[0])] = values       # the root's channels replace its offset
        else:
            rotation = rotation @ axis_rotation(channel[0], values)
    return rotation, place


def turns_and_positions(motion: Motion, unit: float = CMU_UNIT_IN_METRES) -> tuple[np.ndarray, np.ndarray]:
    """For every frame and joint: how far the joint has turned from the file's zero pose
    [frame, joint, 3, 3], and where it is [frame, joint, xyz] in metres."""
    turns = np.zeros((len(motion.frames), len(motion.joints), 3, 3))
    positions = np.zeros((len(motion.frames), len(motion.joints), 3))
    for number, joint in enumerate(motion.joints):
        rotation, place = own_motion(motion, joint)
        if joint.parent < 0:
            turns[:, number], positions[:, number] = rotation, place
        else:
            parent_turn = turns[:, joint.parent]
            turns[:, number] = parent_turn @ rotation
            positions[:, number] = positions[:, joint.parent] + np.einsum("fij,fj->fi", parent_turn, place)
    return FROM_FILE_AXES @ turns @ FROM_FILE_AXES.T, positions @ FROM_FILE_AXES.T * unit
