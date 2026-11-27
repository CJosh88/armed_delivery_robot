"""
A looping walk or run taken along a path on the floor.

The clip turns over once for every stretch of path as long as its own stride
(its "travel"), whatever the speed asked for. That is what keeps the feet from
sliding: at another speed than the clip's own the steps come quicker or
slower, never longer than the legs make them.

A path is a list of points (x, y) on the scene's floor. The character keeps to
it exactly and looks along it; round a corner it turns over about a pace.
"""

import math
from bisect import bisect_right

from mathutils import Quaternion, Vector

from in_blender.motion.library import Clip
from in_blender.motion.pose import UP, Placement, Pose

LOOKS_AHEAD = 0.35          # metres before and after where it is, between which the character takes its direction


class Path:
    def __init__(self, points: list[tuple[float, float]]):
        places = [Vector((x, y, 0.0)) for x, y in points]
        # A point given twice in a row would be a stretch with no direction.
        self.points = [place for number, place in enumerate(places) if number == 0 or (place - places[number - 1]).length > 1e-6]
        self.reached = [0.0]            # metres of path up to each point
        for before, after in zip(self.points, self.points[1:]):
            self.reached.append(self.reached[-1] + (after - before).length)

    @property
    def length(self) -> float:
        return self.reached[-1]

    def point(self, metres: float) -> Vector:
        """The place so many metres along the path; before its start and past its end the first and last stretch run on."""
        stretch = min(max(bisect_right(self.reached, metres) - 1, 0), len(self.points) - 2)
        share = (metres - self.reached[stretch]) / (self.reached[stretch + 1] - self.reached[stretch])
        return self.points[stretch].lerp(self.points[stretch + 1], share)

    def heading(self, metres: float) -> float:
        """The direction of travel there, in radians: 0 along +X."""
        along = self.point(metres + LOOKS_AHEAD) - self.point(metres - LOOKS_AHEAD)
        return math.atan2(along.y, along.x)


def along(clip: Clip, path: list[tuple[float, float]], speed: float, fps: float = 24.0, begins_in: float = 0.0) -> list[Pose]:
    """The poses, one per frame, of a looping clip taken along the path at `speed` metres a second,
    from the path's start to its end. begins_in is the frame of the clip the walk begins in."""
    route = Path(path)
    stride = clip.travel.length
    clip_heads = math.atan2(clip.travel.y, clip.travel.x)
    frames = math.ceil(route.length / speed * fps)
    poses = []
    for frame in range(frames + 1):
        metres = min(frame * speed / fps, route.length)
        placement = Placement(Quaternion(UP, route.heading(metres) - clip_heads), route.point(metres))
        poses.append(placement.of(clip.pose_in_place(begins_in + metres / stride * clip.last)))
    return poses
