"""
Where the motion library keeps its files, and the stamp that says what a built
library was made from.

The recordings are fetched as the asset "cmu_motion_capture" (assets/motion.json).
in_blender/build_people_motions.py bakes them onto the characters of
HOME/built/people.blend and writes HOME/built/motions.blend, which holds nothing
but Actions. Every Action carries the stamp of its character: a digest of the
clip list, the manifest of the recordings, the code that bakes, and the
character's own skeleton at rest. A library is refused when its stamp is not
the one the sources give now.
"""

import hashlib
from pathlib import Path

from in_blender.home import ASSETS, BUILT, REPO
from in_blender.motion.skeleton import Skeleton

RECORDINGS = ASSETS / "cmu_motion_capture"
PEOPLE_FILE = BUILT / "people.blend"
MOTIONS_FILE = BUILT / "motions.blend"
MOTION = Path(__file__).resolve().parent
CLIP_LIST = MOTION / "clips.json"
# The modules whose change alters what is baked.
BAKED_BY = ("bvh", "floor", "source_clip", "biped", "pose", "skeleton", "limb_fit", "grip", "two_hands",
            "retarget", "pin_feet", "measure", "bake", "keying", "library", "clip_list", "prepare", "mirror", "bat_hold")
ADVICE = f"run {REPO / 'setup.sh'}"


def sources() -> list[Path]:
    """Every file whose change makes a built library out of date."""
    return [CLIP_LIST, REPO / "assets" / "motion.json", *(MOTION / f"{module}.py" for module in BAKED_BY)]


def stamp(skeleton: Skeleton) -> str:
    """The digest of everything a character's Actions are made from."""
    digest = hashlib.sha256()
    for path in sources():
        digest.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    for name in skeleton.names:
        numbers = [*skeleton.head[name], *(value for row in skeleton.rest[name] for value in row)]
        digest.update(f"{name}|{skeleton.parent[name]}|{' '.join(f'{number:.5f}' for number in numbers)}\n".encode())
    return digest.hexdigest()
