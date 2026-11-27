"""
Writes ASSETS.md, the list of every downloaded asset with its source and
licence, from the manifests (assets/*.json) that setup.sh downloads from. Run
it after changing a manifest, so that the list cannot drift from what is used.

Usage:
    python src/list_assets.py
"""

import json

from paths import MANIFESTS, REPO

INTRODUCTION = """# Assets

Everything here is downloaded by `setup.sh` (through `src/fetch_assets.py`) from
the address given in the manifests under `assets/`, and checked against the
SHA-256 recorded there. Nothing needs an account or a paid licence, and no asset
file is kept in this repository. This list is written by `src/list_assets.py`;
change the manifests, not this file.

The scene itself (the layout, what is built from these assets, the robot) is
original work of this project.

## Software

| What | Licence | Source |
|---|---|---|
| Blender 4.5 LTS, with Cycles | GPL-3.0-or-later | https://www.blender.org |
| NumPy | BSD-3-Clause | https://numpy.org |
| Pillow | MIT-CMU | https://python-pillow.org |
| MCP Python SDK | MIT | https://github.com/modelcontextprotocol/python-sdk |
| OpenAI Python library | Apache-2.0 | https://github.com/openai/openai-python |
| FFmpeg, with libx264, libvpx and libvorbis | GPL-2.0-or-later as built by Ubuntu | https://ffmpeg.org |
"""


def megabytes(asset: dict) -> str:
    total = sum(file.get("bytes", 0) for file in asset["files"])
    return f"{total / 1e6:.1f}" if total else ""


def table_of(assets: list[dict]) -> list[str]:
    lines = ["| Asset | Used for | Source | Author | Licence | MB |", "|---|---|---|---|---|---|"]
    for asset in assets:
        source = f"[{asset['source']}]({asset['page']})" if asset.get("page") else asset["source"]
        lines.append(f"| {asset['name']} | {asset.get('used_for', '')} | {source} | {asset.get('author', '')} "
                     f"| {asset['licence']} | {megabytes(asset)} |")
    return lines


def credits_of(assets: list[dict]) -> list[str]:
    """The notices some licences ask to be kept with the asset, once each."""
    notices = dict.fromkeys(asset["credit"] for asset in assets if asset.get("credit"))
    return [f"- {notice}" for notice in notices]


def main() -> None:
    lines = [INTRODUCTION]
    for manifest in sorted(MANIFESTS.glob("*.json")):
        assets = json.loads(manifest.read_text())["assets"]
        if not assets:
            continue
        lines += [f"## {manifest.stem.replace('_', ' ').capitalize()} (`assets/{manifest.name}`)", ""]
        lines += table_of(assets)
        if credits_of(assets):
            lines += ["", "Notices:", ""] + credits_of(assets)
        lines.append("")
    (REPO / "ASSETS.md").write_text("\n".join(lines))
    print(f"wrote {REPO / 'ASSETS.md'}")


if __name__ == "__main__":
    main()
