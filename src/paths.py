"""
Where things are.

REPO is this repository. HOME holds everything setup.sh puts on the machine,
none of which is in the repository: Blender, the Python environment, the
downloaded assets, and the people and motions built from them. It is the
folder local/ of the repository unless ROBOT_HOME names another place.
ROBOT_CACHE moves the downloaded archives alone, for instance to a disk that
outlives the machine, so that a second setup does not fetch them again.
"""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("ROBOT_HOME", REPO / "local"))
CACHE = Path(os.environ.get("ROBOT_CACHE", HOME / "cache"))

MANIFESTS = REPO / "assets"             # one JSON file per group of assets: building, people, motion...
DOWNLOADS = CACHE / "downloads"
ASSETS = HOME / "assets"
BUILT = HOME / "built"
IN_BLENDER = REPO / "in_blender"
RUNS = REPO / "runs"                    # where run_sessions.py records sessions unless told another folder
