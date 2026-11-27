"""
Where this machine keeps what setup.sh fetched and built: the same folder
src/paths.py names for the code outside Blender.
"""

import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("ROBOT_HOME", REPO / "local"))
ASSETS = HOME / "assets"
BUILT = HOME / "built"
