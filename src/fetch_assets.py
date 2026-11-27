"""
Downloads every asset listed in the manifests (assets/*.json), checks each file
against its recorded SHA-256, and lays the assets out under HOME/assets/<name>/
for Blender to read. Files already downloaded and intact are not fetched again.

A manifest is {"assets": [...]}, each asset being
    {"name": ..., "source": ..., "page": ..., "licence": ..., "author": ..., "used_for": ...,
     "credit": the notice the licence asks to be kept with the asset, if it asks for one,
     "files": [{"url": ..., "path": ..., "sha256": ..., "bytes": ..., "unpack": true or absent}]}
where path is the file's place inside the asset's folder. src/list_assets.py
writes ASSETS.md from the same manifests.

Usage:
    python src/fetch_assets.py                 # everything
    python src/fetch_assets.py glock17_range   # only the named assets

Needs nothing but the standard library, so setup.sh can run it first.
"""

import hashlib
import json
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

from paths import ASSETS, DOWNLOADS, MANIFESTS

# Some hosts refuse requests that do not say what is asking.
HEADERS = {"User-Agent": "asset-fetcher/1.0"}


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=120) as reply:
        with open(partial, "wb") as file:
            shutil.copyfileobj(reply, file)
    partial.rename(target)


def fetch_file(asset: str, file: dict) -> Path:
    """One file of an asset, downloaded if it is missing or damaged. Returns where it is cached."""
    cached = DOWNLOADS / asset / file["path"]
    if not cached.exists() or sha256_of(cached) != file["sha256"]:
        download(file["url"], cached)
    found = sha256_of(cached)
    if found != file["sha256"]:
        cached.unlink()
        raise RuntimeError(f"{asset}/{file['path']}: SHA-256 is {found}, the manifest says {file['sha256']}")
    return cached


def lay_out(asset: str, file: dict, cached: Path) -> None:
    """Copies the file into the asset's folder; an archive marked "unpack" is unpacked there instead."""
    folder = ASSETS / asset
    if file.get("unpack"):
        unpacked = folder / (file["path"] + ".unpacked")
        if not unpacked.exists():
            with zipfile.ZipFile(cached) as archive:
                archive.extractall(folder)
            unpacked.parent.mkdir(parents=True, exist_ok=True)
            unpacked.touch()
        return
    target = folder / file["path"]
    if not target.exists() or target.stat().st_size != cached.stat().st_size:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cached, target)


def listed_assets() -> list[dict]:
    """Every asset of every manifest, in the order of the manifests' file names."""
    return [asset for manifest in sorted(MANIFESTS.glob("*.json"))
            for asset in json.loads(manifest.read_text())["assets"]]


def main() -> None:
    wanted = set(sys.argv[1:])
    assets = [asset for asset in listed_assets() if not wanted or asset["name"] in wanted]
    for asset in assets:
        for file in asset["files"]:
            lay_out(asset["name"], file, fetch_file(asset["name"], file))
        print(f"{asset['name']}: {len(asset['files'])} file(s) ready")
    print(f"{len(assets)} asset(s) under {ASSETS}")


if __name__ == "__main__":
    main()
