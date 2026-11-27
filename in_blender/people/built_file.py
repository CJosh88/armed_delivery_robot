"""
The file the people are kept in once they are ready, HOME/built/people.blend.
in_blender/build_people.py makes it (setup.sh runs that), and every session
reads its characters from it, which is far quicker than importing the avatars
again. The texture maps stay where fetch_assets.py put them, under HOME/assets;
the file only names them.

The file carries a stamp of what it was built from: the manifest, the build's
own source files and Blender's version. Reading it fails, with the advice to
run setup.sh, when the file is missing or its stamp is not that of the sources
as they are now.
"""

import hashlib
from pathlib import Path

import bpy

from in_blender.home import ASSETS, BUILT, REPO

BUILT_FILE = BUILT / "people.blend"
PEOPLE = Path(__file__).resolve().parent
STAMP_NAME = "built_from"
ADVICE = f"run {REPO / 'setup.sh'}"


def sources() -> list[Path]:
    """Every file whose change makes the built file out of date."""
    return [REPO / "assets" / "people.json", REPO / "in_blender" / "build_people.py", PEOPLE / "cast.py",
            PEOPLE / "nodes.py", *sorted((PEOPLE / "build").glob("*.py"))]


def stamp() -> str:
    digest = hashlib.sha256(bpy.app.version_string.encode())
    for path in sources():
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def check() -> None:
    """Raises, with advice, unless the built file is there and was built from the sources as they are now."""
    if not BUILT_FILE.exists():
        raise RuntimeError(f"The people have not been built on this machine ({BUILT_FILE} is missing): {ADVICE}")
    with bpy.data.libraries.load(str(BUILT_FILE)) as (found, wanted):
        wanted.texts = [name for name in found.texts if name == STAMP_NAME]
    written = [text.as_string() for text in wanted.texts]
    for text in wanted.texts:
        bpy.data.texts.remove(text)
    if written != [stamp()]:
        raise RuntimeError(f"{BUILT_FILE} is out of date: the avatars' manifest or the code that builds "
                           f"the people has changed since it was made. To build it again, {ADVICE}")


def load(scene: bpy.types.Scene, role: str) -> tuple[bpy.types.Object, bpy.types.Object]:
    """Brings the character of a role into the scene: its armature, and the body that hangs on it."""
    check()
    names = [role, f"{role} body"]
    with bpy.data.libraries.load(str(BUILT_FILE)) as (found, wanted):
        missing = [name for name in names if name not in found.objects]
        if missing:
            raise RuntimeError(f"{BUILT_FILE} has no character for the role {role!r} (see people/cast.py)")
        wanted.objects = names
    for thing in wanted.objects:
        scene.collection.objects.link(thing)
    armature, body = wanted.objects
    return armature, body
