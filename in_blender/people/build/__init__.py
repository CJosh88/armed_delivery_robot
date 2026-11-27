"""
What only in_blender/build_people.py needs: turning the avatars as they come
from the library into characters ready for the scene.

    rocketbox.py    one avatar imported, in metres, standing at the origin and facing +X
    twist.py        a second bone in each forearm, so that it can twist along its length
    surfaces.py     which of its faces are skin, eyes, mouth, cloth, footwear, helmet
    materials.py    the material each of those is given
    smoothing.py    the flat faces rounded off

A change to any file here makes the built file out of date (built_file.py).
"""
