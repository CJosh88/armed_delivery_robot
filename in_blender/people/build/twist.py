"""
Gives each forearm a second bone, which the library's skeleton lacks. When a
hand is rolled over (palm up, palm down), a real forearm twists along its whole
length: the skin at the wrist goes round with the hand and the skin at the
elbow stays. With one bone for the forearm, all of that turn lands in the elbow
and wrings it like a cloth.

The twist bone lies along the forearm bone and hangs on it. The forearm's skin
is shared out between the two, more to the twist bone the nearer the wrist, and
posing.py turns the twist bone as far as the hand is rolled.
"""

import bpy

from in_blender.people.build.rocketbox import BIPED, TWIST_BONE

# Along the forearm from the elbow (0) to the wrist (1): where the skin starts to follow the twist
# bone, and where it follows it fully.
TWIST_STARTS, TWIST_COMPLETE = 0.12, 0.95


def add_forearm_twists(armature: bpy.types.Object, body: bpy.types.Object) -> None:
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    for side in "LR":
        forearm = armature.data.edit_bones[f"{BIPED} {side} Forearm"]
        twist = armature.data.edit_bones.new(f"{BIPED} {side} {TWIST_BONE}")
        twist.head, twist.tail, twist.roll, twist.parent = forearm.head, forearm.tail, forearm.roll, forearm
    bpy.ops.object.mode_set(mode="OBJECT")
    for side in "LR":
        share_out_skin(armature, body, f"{BIPED} {side} Forearm", f"{BIPED} {side} {TWIST_BONE}")


def share_out_skin(armature: bpy.types.Object, body: bpy.types.Object, forearm_name: str, twist_name: str) -> None:
    """Moves part of every vertex's forearm weight to the twist bone, by how far along the forearm the vertex is."""
    forearm = armature.data.bones[forearm_name]
    elbow, along = forearm.head_local, (forearm.tail_local - forearm.head_local) / forearm.length ** 2
    forearm_group, twist_group = body.vertex_groups[forearm_name], body.vertex_groups.new(name=twist_name)
    for vertex in body.data.vertices:
        weight = next((group.weight for group in vertex.groups if group.group == forearm_group.index), 0.0)
        if weight:
            share = eased((vertex.co - elbow).dot(along))
            forearm_group.add([vertex.index], weight * (1.0 - share), "REPLACE")
            twist_group.add([vertex.index], weight * share, "REPLACE")


def eased(along: float) -> float:
    """0 up to where the twist starts, 1 from where it is complete, and a smooth step in between."""
    share = min(1.0, max(0.0, (along - TWIST_STARTS) / (TWIST_COMPLETE - TWIST_STARTS)))
    return share * share * (3.0 - 2.0 * share)
