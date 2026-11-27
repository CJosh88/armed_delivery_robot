"""
Makes the people's movements ready, once per machine: bakes every clip of the
clip list (motion/clips.json) from the fetched CMU recordings onto each
character it is for, and saves them as HOME/built/motions.blend, a file of
nothing but Actions named <role>.<clip>. setup.sh runs this inside Blender,
after build_people.py has made the characters:

    blender --background --factory-startup --disable-autoexec --python in_blender/build_people_motions.py

Each character gets its own bake, because the legs are fitted to its own bones
and the floor is found with its own body. Every Action carries what a scene
needs to play it (its marks, whether it loops and what it then covers per
round, where it ends and how far it turns) and the stamp of what it was built
from (motion/files.py). What is printed for each clip is the check of the bake.
"""

import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from in_blender.motion import bat_hold, clip_list, files, keying, measure, prepare  # noqa: E402
from in_blender.motion.bake import baked_poses  # noqa: E402
from in_blender.motion.clip_list import ClipSpec  # noqa: E402
from in_blender.motion.library import Clip  # noqa: E402
from in_blender.motion.pose import Pose  # noqa: E402
from in_blender.motion.retarget import size_ratio  # noqa: E402
from in_blender.motion.skeleton import Skeleton  # noqa: E402
from in_blender.motion.two_hands import TwoHandedGrip  # noqa: E402

ROUNDS_CHECKED = 3


def bake_role(role: str, clips: list[ClipSpec], all_clips: list[ClipSpec]) -> list[bpy.types.Action]:
    armature = bpy.data.objects[role]
    skeleton = Skeleton.of(armature)
    stamp = files.stamp(skeleton)
    grip = TwoHandedGrip(skeleton)
    standings, actions = {}, []
    for spec in clips:
        started = time.time()
        source = prepare.prepared(spec, skeleton, standings)
        poses = baked_poses(armature, skeleton, source, spec.touching, grip, prepare.grip_weights(spec), spec.loop)
        if spec.bat_points:
            poses = [bat_hold.as_asked(grip, pose, spec.bat_points, spec.fists_moved) for pose in poses]
        clip = Clip(spec.name, poses, spec.marks, spec.loop, Vector(source.travel) * size_ratio(skeleton, source),
                    clip_list.footing_of(spec, all_clips), math.degrees(turned(skeleton, poses)))
        actions.append(as_action(role, spec, skeleton, clip, stamp))
        print(f"{role}.{spec.name}: {len(poses)} frames in {time.time() - started:.1f} s; "
              f"{checked(skeleton, clip, grip if spec.both_hands else None)}")
    return actions


def as_action(role: str, spec: ClipSpec, skeleton: Skeleton, clip: Clip, stamp: str) -> bpy.types.Action:
    action = bpy.data.actions.new(f"{role}.{spec.name}")
    keying.write(action, skeleton, clip.poses)
    action["clip"], action["built_from"] = spec.name, stamp
    action["source"], action["what"] = f"CMU {spec.cmu} frames {spec.first}-{spec.last}", spec.what
    action["marks"], action["loops"], action["travel"] = dict(spec.marks), spec.loop, list(clip.travel)
    action["footing"], action["turns_degrees"], action["ends_at"] = clip.footing, clip.turns, list(clip.ends_at)[:2]
    return action


def turned(skeleton: Skeleton, poses: list[Pose]) -> float:
    """How far the hips turn about the vertical over the clip, in radians, counted on past half a turn."""
    total, before = 0.0, skeleton.heading(poses[0])
    for pose in poses[1:]:
        heading = skeleton.heading(pose)
        total += (heading - before + math.pi) % (2 * math.pi) - math.pi
        before = heading
    return total


def checked(skeleton: Skeleton, clip: Clip, grip: TwoHandedGrip | None) -> str:
    """What the measurements say of a baked clip. A looping clip is played three times round, travelling."""
    played = [clip.pose_at(frame) for frame in range(ROUNDS_CHECKED * clip.last + 1)] if clip.loops else clip.poses
    frames = measure.frames_of(skeleton, played)
    wanders = measure.foot_wander(skeleton, frames)
    twists = measure.twists(skeleton, frames)
    worst = {part: max((angles[1] for bone, angles in twists.items() if part in bone), default=0.0)
             for part in ("Thigh", "UpperArm")}
    feet = f"planted feet wander {max(wanders) * 1000:.0f} mm at most over {len(wanders)} plants" if wanders \
        else "no foot is planted"
    said = [feet, f"knees twisted {worst['Thigh']:.0f} and elbows {worst['UpperArm']:.0f} degrees at worst"]
    sharpest, bone = measure.sharpest_turn(played)
    if bone:
        said.append(f"sharpest turn in a frame {sharpest:.0f} degrees ({bone.removeprefix('Bip01 ')})")
    if grip:
        apart = [grip.apart(orientation, position)[0] * 1000 for orientation, position in frames]
        said.append(f"fists {min(apart):.0f} to {max(apart):.0f} mm apart on the handle")
    return "; ".join(said)


def main() -> None:
    if not files.PEOPLE_FILE.exists():
        raise SystemExit(f"{files.PEOPLE_FILE} is missing: the characters are built first, by in_blender/build_people.py")
    bpy.ops.wm.open_mainfile(filepath=str(files.PEOPLE_FILE), use_scripts=False)
    clips = clip_list.read()
    actions = []
    for role in sorted({role for spec in clips for role in spec.roles}):
        actions += bake_role(role, [spec for spec in clips if role in spec.roles], clips)
    files.MOTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(files.MOTIONS_FILE), set(actions), fake_user=True)
    print(f"wrote {files.MOTIONS_FILE}: {len(actions)} actions")


if __name__ == "__main__":
    main()
