"""
Where the downloaded assets are on this machine (see src/paths.py and setup.sh).
"""

from pathlib import Path

from in_blender.home import ASSETS, BUILT  # noqa: F401


def asset_folder(name: str) -> Path:
    """The folder of one asset of the manifests. Says how to get it when it is not there."""
    folder = ASSETS / name
    if not folder.is_dir():
        raise FileNotFoundError(f"asset {name!r} is not in {ASSETS}: run setup.sh, or src/fetch_assets.py {name}")
    return folder
