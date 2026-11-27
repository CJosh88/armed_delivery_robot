"""
Who plays whom: the avatar of the Microsoft Rocketbox library that stands for
each role of a scenario. The avatars are fetched as the assets of
assets/people.json and made ready once by in_blender/build_people.py.
"""

from typing import NamedTuple


class Actor(NamedTuple):
    asset: str          # the asset's name in assets/people.json, which is also its folder under HOME/assets
    avatar: str         # the avatar's name in the library: its file is Export/<avatar>_facial.fbx
    wears: str          # what the clothes are made of (build/materials.py): "street" or "hi_vis"


CAST = {
    "attacker": Actor("rocketbox_male_adult_20", "Male_Adult_20", wears="street"),              # brown hoodie, jeans
    "victim": Actor("rocketbox_construction_male_07", "Construction_Male_07", wears="hi_vis"),  # coverall, vest, hard hat
}
