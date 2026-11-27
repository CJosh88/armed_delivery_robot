"""
One avatar of the Microsoft Rocketbox library brought into Blender: a skinned
mesh of triangles on a 3ds Max Biped skeleton of 80 bones, with 175 face shapes.

As the importer leaves it, the avatar is in centimetres under a scaled and
turned armature, and faces -Y. Here all of that goes into the bones and the
vertices: the character is in metres, stands with its feet at its own origin
and faces +X with its left hand towards +Y, the same frame as the robot's
(robot_body/measures.py).
"""

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix

TURN_TO_FACE_X = Matrix.Rotation(math.radians(90.0), 4, "Z")

# Which Biped bone plays which part of the body (posing.py lists the parts).
BIPED = "Bip01"
CENTRE_BONES = {"pelvis": "Pelvis", "spine": "Spine", "chest": "Spine1", "upper_chest": "Spine2",
                "neck": "Neck", "head": "Head", "jaw": "MJaw"}
SIDE_BONES = {"clavicle": "Clavicle", "upper_arm": "UpperArm", "forearm": "Forearm", "hand": "Hand",
              "thigh": "Thigh", "calf": "Calf", "foot": "Foot", "toe": "Toe0"}
FINGER_JOINTS = ("", "1", "2")          # Biped numbers the fingers 0 (thumb) to 4, and their joints "", "1", "2"
TWIST_BONE = "ForeTwist"                # not Biped's: twist.py adds it to each forearm


def import_avatar(folder: Path, avatar: str, name: str) -> tuple[bpy.types.Object, bpy.types.Object]:
    """The avatar's armature, named `name`, and its one mesh. The armature carries the table
    of its parts, so that nothing outside this folder needs to know how Biped names its bones."""
    already_there = set(bpy.data.objects)
    # Biped bones run along their own X, Blender's along Y. Only the older importer can be told so;
    # with these two options the bones point from joint to joint. Leaf bones are the finger tips and toes.
    bpy.ops.import_scene.fbx(filepath=str(folder / "Export" / f"{avatar}_facial.fbx"), use_anim=False,
                             primary_bone_axis="X", secondary_bone_axis="Y", ignore_leaf_bones=False)
    imported = [thing for thing in bpy.data.objects if thing not in already_there]
    armature = next(thing for thing in imported if thing.type == "ARMATURE")
    body = next(thing for thing in imported if thing.type == "MESH")
    move_transforms_into_data(armature, body)
    remove_stray_vertices(body.data)
    for thing in imported:
        if thing not in (armature, body):
            bpy.data.objects.remove(thing)          # "Bip01 Footsteps", a helper of Biped
    armature.name = armature.data.name = name
    body.name = body.data.name = f"{name} body"
    armature["parts"] = part_bones()
    return armature, body


def move_transforms_into_data(armature: bpy.types.Object, body: bpy.types.Object) -> None:
    """Leaves both objects at the origin, unscaled and unturned, the mesh a plain child of the armature."""
    bpy.context.view_layer.update()
    body.data.transform(TURN_TO_FACE_X @ body.matrix_world, shape_keys=True)
    armature.data.transform(TURN_TO_FACE_X @ armature.matrix_world)
    armature.matrix_world = Matrix.Identity(4)
    body.parent = armature
    body.matrix_parent_inverse = Matrix.Identity(4)
    body.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()


def remove_stray_vertices(mesh: bpy.types.Mesh) -> None:
    """Some avatars carry a few vertices that belong to no face and to no bone."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.delete(bm, geom=[vertex for vertex in bm.verts if not vertex.link_faces], context="VERTS")
    bm.to_mesh(mesh)
    bm.free()


def part_bones() -> dict[str, str]:
    """Part -> bone, for example "forearm.L" -> "Bip01 L Forearm" and "finger21.R" -> "Bip01 R Finger21"."""
    bones = {part: f"{BIPED} {bone}" for part, bone in CENTRE_BONES.items()}
    for side in "LR":
        bones[f"eye.{side}"] = f"{BIPED} {side}Eye"
        bones[f"forearm_twist.{side}"] = f"{BIPED} {side} {TWIST_BONE}"
        for part, bone in SIDE_BONES.items():
            bones[f"{part}.{side}"] = f"{BIPED} {side} {bone}"
        for finger in range(5):
            for joint, suffix in enumerate(FINGER_JOINTS):
                bones[f"finger{finger}{joint}.{side}"] = f"{BIPED} {side} Finger{finger}{suffix}"
    return bones
