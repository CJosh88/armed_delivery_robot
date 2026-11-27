"""
Makes the people ready, once per machine: imports the avatar of every role
(people/cast.py) from the fetched assets, gives it forearms that twist, its
materials and a smooth surface (people/build/), and saves them all as
HOME/built/people.blend with a stamp of what they were built from
(people/built_file.py). setup.sh runs this inside Blender:

    blender --background --factory-startup --disable-autoexec --python in_blender/build_people.py
"""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from in_blender.people import built_file  # noqa: E402
from in_blender.people.build import materials, rocketbox, smoothing, surfaces, twist  # noqa: E402
from in_blender.people.cast import CAST, Actor  # noqa: E402


def build_character(role: str, actor: Actor) -> None:
    folder = built_file.ASSETS / actor.asset
    armature, body = rocketbox.import_avatar(folder, actor.avatar, role)
    twist.add_forearm_twists(armature, body)
    kinds = surfaces.sort_out(body)
    for slot, surface in zip(body.material_slots, kinds):
        slot.material = materials.make(surface, folder / "Textures", role, actor.wears)
    smoothing.smooth(body, kinds)
    # Lets a material lay patterns out over the body as it stands at rest, so that they do not swim when it bends.
    body.add_rest_position_attribute = True
    print(f"{role}: {actor.avatar}, {len(body.data.polygons)} faces, "
          f"materials {[slot.material.name for slot in body.material_slots]}")


def remove_what_the_importer_left() -> None:
    """The library's own materials and the images they name on the artist's disk."""
    for group in (bpy.data.materials, bpy.data.images):
        for item in [item for item in group if item.users == 0]:
            group.remove(item)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for role, actor in CAST.items():
        build_character(role, actor)
    remove_what_the_importer_left()
    bpy.data.texts.new(built_file.STAMP_NAME).write(built_file.stamp())
    built_file.BUILT_FILE.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0      # no people.blend1 beside it with the build before
    bpy.ops.wm.save_as_mainfile(filepath=str(built_file.BUILT_FILE))
    print(f"wrote {built_file.BUILT_FILE}")


if __name__ == "__main__":
    main()
